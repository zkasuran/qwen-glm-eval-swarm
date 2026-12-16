# How we built 123 evaluation datasets with Qwen 4 Max and GLM 5.4

![A dark banner card that reads 123 evaluation datasets in 8 h 35 min, Qwen4-Max first and GLM-5.4 behind it, with 20,618 rows and 139 merged jobs](assets/cover-1600x640.png)

I am a GMI Cloud Clouder (a community ambassador, not an employee). Everything below ran on 16 December 2026 with opencode v2.4.2 and a real GMI API key. Every number comes from the run record and every terminal image is a capture of a real run. An AI agent (Kiro) drafted this post from that record at my request and published it, so DEV marks it as fully autonomous.

Telegraph is an open network where miners answer requests by task type (an "intent") and evaluators score the answers. During its Season II window contributors can add evaluation rows to each intent: a question, a better answer, a worse answer and a truth sentence a judge can check. The network listed 136 intents. We gave the work to seven coding agents at a time, ran Qwen4-Max on GMI Cloud first and kept GLM-5.4 behind it as the fallback. This post is the how and the what, with the numbers and the bugs we found on the way.

## What you get

A repeatable way to turn one model account into a reviewed dataset factory: a runner that keeps seven agents busy, a gate that refuses a merge unless the rows pass and a script that asks every source again. On 16 December 2026 it produced 123 datasets in 8 hours and 35 minutes.

| Measure | Value |
|---|---|
| Jobs (123 first runs plus 17 revisions) | 140: 139 merged, 1 skipped |
| Datasets and rows | 123 datasets, 20,618 rows, 150 to 198 rows each |
| Grounding | 82 on a public source, 41 constructed with a computed truth |
| Finished on Qwen4-Max or GLM-5.4 | 129 and 10 |
| Time per job (all its runs) | median 22.4 min, p90 40.3 min, max 77.3 min |
| Tool calls per job (all its runs) | median 71, max 236 |
| Wall clock | 8 h 35 min (11:37Z to 20:13Z) |
| Tokens | 19.24M input, 11.69M output, 973.24M cached input |
| Cost at the prices in our config | 184.99 USD |
| Provider retries | 6 in 9,012 steps |

## What you need

- opencode v2.4.2 or newer, git and Python 3.
- The companion files from https://github.com/zkasuran/qwen-glm-eval-swarm (clone it and run every command below from its folder).
- A GMI Cloud API key from the GMI console, exported in your shell and kept out of files:

```bash
export GMI_API_KEY="paste-your-key-here"
```

## Step 1: Check that your key sees both models

```bash
./scripts/check_models.sh
```

You should see both ids with their context length.

![Terminal output of check_models.sh listing Qwen/Qwen4-Max with context 1000000 and zai-org/GLM-5.4 with context 1048576](assets/01-models.png)

## Step 2: Point opencode at GMI Cloud and ask both models one question

GMI Cloud serves both models behind one OpenAI compatible endpoint, so one provider block covers them. This is the core of the provider block (the full `config/opencode.json` also sets prices so opencode reports a cost). The key stays in the environment:

```json
"provider": {
  "gmi": {
    "npm": "@ai-sdk/openai-compatible",
    "name": "GMI Cloud",
    "options": { "baseURL": "https://api.gmi-serving.com/v1", "apiKey": "{env:GMI_API_KEY}" },
    "models": {
      "Qwen/Qwen4-Max": { "name": "Qwen4-Max", "limit": { "context": 1000000, "output": 64000 } },
      "zai-org/GLM-5.4": { "name": "GLM-5.4", "limit": { "context": 1048576, "output": 64000 } }
    }
  }
}
```

Save the full file as `~/.config/opencode/opencode.json`, then ask each model the same thing:

```bash
opencode run -m gmi/Qwen/Qwen4-Max "What is 17 times 23? Reply with the number only."
opencode run -m gmi/zai-org/GLM-5.4 "What is 17 times 23? Reply with the number only."
```

Both should answer 391. The two times below come from one run each, so read them as a smoke test and not as a speed comparison.

![Terminal output of two opencode runs, Qwen4-Max and GLM-5.4, both answering 391 in 3.75 and 5.29 seconds](assets/02-two-models.png)

## Step 3: Describe a job as a goal and an accept list

One job is one intent and one folder. The goal tells the agent what to build and the accept list says what must be true before it may stop. In our words, the core of every goal was the same:

```text
Deliver 150 to 200 rows in intents/<NAME>/rows.jsonl, built by gen.py from public data that it
caches in cache/, with facts.jsonl, card.json and SOURCES.md. At least 60 distinct scenarios and no
scenario in more than 3 rows. Rebuild must give the same bytes with --offline.
```

A row carries the question, the truth, a better answer, a worse answer and the short facts a good answer must contain. This is one row of the TVL dataset (total value locked on DefiLlama):

![Terminal output of show_rows.py for one TVL_LOOKUP row with prompt, truth, a chosen answer, a rejected answer and four facts](assets/03-one-row.png)

The worse answer is never random noise. It is the better answer with one believable mistake, such as a swapped side or a stale date. It must also lack at least one fact of its row.

## Step 4: Put a gate in front of the merge

Each job works on its own branch. The runner merges it only after three checks: a static check of the files it touched, the library tests when the shared code changed and a quick rows checker over every dataset. The checker enforces the rules that kept the datasets honest: 150 or more rows, varied prompts, several kinds of mistake and no sentence that marks one side only. Before it stops, each agent also has to pass the offline rebuild, which must give identical bytes. We run it again when a dataset is staged for upload.

```bash
python3 tools/check_rows.py --intent GAME_RESULT_GENERAL --regen
```

Look for `rebuilt offline: identical`. That one line later caught a bug that no reading of the rows had found (Step 7).

![Terminal output of the rows checker for GAME_RESULT_GENERAL: PASS, rebuilt offline identical, 158 rows, 3 sources, grounding public](assets/04-gate.png)

## Step 5: Run seven agents with Qwen4-Max first and GLM-5.4 behind it

The runner is a small script we wrote (it is not published yet). Every job starts a new opencode session on the first model of a two line file: `gmi/Qwen/Qwen4-Max`, then `gmi/zai-org/GLM-5.4`. If a run ends before the agent writes its result or the endpoint returns an error, the runner resumes the same session on the next model. It did that 10 times in 140 jobs: 8 times because the run ended early and twice on an upstream error. GLM-5.4 finished all ten of those sessions. The other 129 merged jobs finished on Qwen4-Max. A job took 22.4 minutes at the median and 40.3 minutes at the 90th percentile with all its runs counted. The slowest one (a summarization dataset) took 77.3 minutes and 151 tool calls in a single run.

![Terminal output of swarm status showing merged 139, skipped 1, models Qwen4-Max then GLM-5.4, max agents 7 and merge mode runner](assets/05-status.png)

The numbers in the table above come from `data/jobs.csv` (one row per job) and this script:

```bash
python3 scripts/stats.py
```

![Terminal output of stats.py with 140 jobs, 129 on Qwen4-Max and 10 on GLM-5.4, plus the usage line with 9012 steps and a cost of 184.99 dollars](assets/06-numbers.png)

## Step 6: Ask every source again

A green gate proves the rows agree with the generator's cache. It cannot prove the cache is right. So we wrote a second script that never reads the cache. For each dataset it asks the live source again (an archive node, a public API, a dataset server) or recomputes the answer from the data in the prompt. Then it compares the numbers with the truth.

It recomputed every row of two datasets: 168 order book rows (656 claims) and 168 wash trading ledgers (879 claims), with no failures. On the baseball results dataset it found 22 wrong rows out of 158:

![Terminal output of the verification script on GAME_RESULT before the revision, three failing rows and a summary of 244 claims passing and 32 failing](assets/07-verify-before.png)

The cause is small. The generator took the game date from the UTC start time. The MLB schedule filters by the local date, so a night game belongs to the next day in UTC and the cited URL then shows another game of the same series:

```bash
python3 scripts/mlb_date_check.py
```

The game that ended Dodgers 4, Blue Jays 11 has a UTC start of 25 October 00:00 but is a 24 October game. The 25 October schedule holds the next game, Dodgers 5, Blue Jays 1.

![Terminal output of mlb_date_check.py: the 24 October game has gameDate 25 October 00:00 UTC and score 4 to 11, the 25 October game has gameDate 26 October and score 5 to 1](assets/09-mlb-dates.png)

## Step 7: Send what you find back as a revision job

A revision is a normal job with a precise goal: what is wrong, how it was measured and what must be true afterwards. We ran 17 of them. The same script then checked the result:

![Terminal output of the verification script on GAME_RESULT after the revision: 276 claims passing, 0 failing](assets/08-verify-after.png)

Five kinds of defect came out of this loop and each one is worth looking for in your own datasets:

1. **A date that means two things.** The UTC start time against the local date above. 22 of 158 rows.
2. **A count with a hidden rule.** A hosts file was counted with its 12 header names (localhost and friends): 90,766 in the rows against 90,754 blocked domains. Another list was off by one.
3. **A silent filter.** The minimum safe version of a package ignored advisories without a CVSS vector. On 9 of 63 rows the "safe" version left a CVE advisory open (log4j-core 2.14.1: 2.17.1 in the row, 2.25.4 in the source).
4. **A stale bytecode file.** One dataset failed its offline rebuild with "reference solution is not green". Python reuses a cached `.pyc` when the source mtime (in whole seconds) and the size match. A broken module and its fix can have the same size. Run with `-B` and a fresh directory:

```bash
python3 scripts/repro_stale_pyc.py
```

![Terminal output of repro_stale_pyc.py: default run exit 1 for both modules, run with -B exit 1 for the broken module and exit 0 for the fixed one](assets/10-stale-pyc.png)

5. **A sentence only one side carries.** In four datasets a fixed sentence marked the better or the worse answer (for example "matching baseline build" in 96 of 160 better answers and in none of the worse ones). A scorer can learn the sentence and skip the content. After the revisions the frames appear on both sides. We also taught every job that had not started yet to re-fetch ten cited URLs before it finished.

## What went wrong and what we did not check

The bugs above sat in generators the agents wrote and every one of them passed the gate. Qwen4-Max finished 129 of the 139 merged jobs and GLM-5.4 finished the other 10 after the runner moved them. What none of us noticed alone was a premise that looked right in the cache, such as the UTC date or the header names in a hosts file. A second look from a script that asks the source again found it.

What we did not check:

- **Not every dataset was verified with the script.** On 16 December 28 datasets were checked with it and 17 more earlier that day with fresh fetches of their primary sources. 78 of the 123 datasets are built but were not verified this way on that day. We will check them before they go anywhere.
- **Most script checks are samples.** Every row went through the script for the baseball results, the order books, the wash trading ledgers and the uptime dataset. The rest were 6 to 40 rows each. 20 baseball rows and 44 uptime rows use layouts the script does not parse.
- **One dataset is waiting for an outage.** The World Bank API answered HTTP 502 or dropped requests for more than an hour, so the 115 rows of one evaluation dataset that cite it could not be asked again (5 claims passed, none failed, 12 rows stayed unchecked). A public mirror held another data release and disagreed by up to 3 percent, so we did not use it as proof.
- **This is not a model comparison.** Qwen4-Max ran 129 jobs and GLM-5.4 ran 10. Those 10 were not chosen at random (they were the sessions the runner moved). The two timings in Step 2 are single calls.
- **The prices are the ones we wrote into the config** (1.5 and 4.5 USD per million input and output tokens for Qwen4-Max, 1.4 and 4.4 for GLM-5.4) so that opencode reports a cost. Check the GMI console for current prices.
- **One day, one run.** The numbers are from 16 December 2026 and we have not repeated the run.

## Files

Everything is in https://github.com/zkasuran/qwen-glm-eval-swarm under the Apache-2.0 license:

- `config/opencode.json`: the exact provider block tested in a clean environment (key from the environment).
- `data/jobs.csv`: one row per job of the run (status, model it finished on, minutes, tool calls, start and merge time).
- `data/usage.txt`: the token and cost totals of the run.
- `scripts/check_models.sh`: Step 1.
- `scripts/stats.py`: repeats every count in the table above from `data/jobs.csv`.
- `scripts/mlb_date_check.py` and `scripts/repro_stale_pyc.py`: the two causes in Steps 6 and 7.

## Links

- opencode: https://opencode.ai
- GMI Cloud docs: https://docs.gmicloud.ai
- Telegraph bounties and rules: https://github.com/telegraphprotocol/bounties
- More on keeping evaluation sets honest on DEV: [Your Golden Dataset Is Rotting](https://dev.to/saurav_bhattacharya/your-golden-dataset-is-rotting-the-eval-oracle-nobody-re-validates-4id3) and [How to run multiple coding agents in parallel without them fighting](https://dev.to/zordhalo/how-to-run-multiple-coding-agents-in-parallel-without-them-fighting-55ai)

Thank you to GMI Cloud for hosting both models behind one endpoint, to the Qwen and Z.ai teams for the models and to the opencode maintainers. The datasets stand on free public sources (DefiLlama, Open-Meteo, the National Weather Service, USGS, MLB, the NHL, CISA, FIRST and many more) and I am grateful to everyone who keeps them open.
