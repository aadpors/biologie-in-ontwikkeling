# BioScope AI-examencoach — Cloudflare Worker

## Status

The Worker is deliberately disabled in `wrangler.jsonc` (`AI_ENABLED: false`). The browser flag in `assets/bioscope-ai-coach-config.js` is also disabled. Deploying this package does not make AI available to students.

## Required secret

The Worker needs a Supabase service-role key only for the server-to-server function that records a successfully generated answer. The key must never be placed in a repository file, browser JavaScript, GitHub Pages configuration, or a chat message.

Set it from a trusted local terminal after authenticating Wrangler with the correct Cloudflare account:

```sh
npx wrangler secret put SUPABASE_SERVICE_ROLE_KEY
```

Paste the key only into Wrangler's secure prompt. Do not commit it. The Worker uses the normal Supabase publishable key for learner authentication and the secret service-role key only for the private AI-use marker RPC. The public RPC rejects learner JWTs, so students cannot forge an AI-use marker directly.

## No-cost constraint

Use the Cloudflare Workers Free plan only. Cloudflare documents a free Workers AI allocation of 10,000 Neurons per day; on Workers Free, requests fail after that allocation is exhausted. Usage above the free allocation requires Workers Paid and is billed. Do not upgrade this account or enable paid billing for this feature. The Worker also enforces a lower internal daily reservation limit, but Cloudflare's Free-plan quota is the final no-charge boundary.

The Worker uses a SQLite-backed Durable Object, which is the Durable Object storage mode supported by Workers Free. Its `wrangler.jsonc` binding uses `new_sqlite_classes`; no key-value-backed Durable Object namespace is required. Workers Free has a 100,000-request daily quota and 10 ms CPU per Worker invocation. The limiter has a separate Free-plan allowance for Durable Object requests. The AI request budget is intentionally lower than the 10,000-Neuron quota.

## Real-model quality evaluation

The nine cases in `ai-exam-bundles/model-evaluation-cases.json` are source-reviewed, but the live model has not yet been evaluated. To collect output for two independent reviewers, use a separate evaluation Worker whose hostname contains `eval`; never enable or test the production Worker.

Use only the dedicated `bioscope-ai-exam-coach-eval.<account>.workers.dev` hostname; the runner rejects the production Worker, arbitrary hosts, custom paths and ports. Use a disposable BioScope learner profile that has no saved first attempts. Its access token is required because the Worker only accepts permanent learner profiles. The runner sends synthetic benchmark answers, records only the normal minimal AI-use marker in Supabase, and does not store student answers or conversation history. The model's generated responses are written to a local temporary JSON file with status `awaiting_human_review`.

### Create the separate evaluation Worker

Run this only in the Cloudflare account that will remain on the Free plan. From the repository root:

```powershell
cd cloudflare/ai-exam-coach
npm install
npm run dry-run:eval
npm run deploy:eval
npx wrangler secret put SUPABASE_SERVICE_ROLE_KEY --config wrangler.eval.jsonc
npx wrangler secret put BIOSCOPE_EVAL_RUNNER_SECRET --config wrangler.eval.jsonc
```

Paste both secrets only into Wrangler's secure prompt. Generate a separate random runner secret (at least 32 random bytes); never reuse the Supabase key. The evaluation config deliberately allows only the non-real origin `https://bioscope-ai-evaluation.invalid`; the benchmark runner sends that origin and the private `X-BioScope-Evaluation-Key` header. Normal pages on `aadpors.github.io` cannot pass the CORS check or the private runner-key check. The production config remains disabled.

### Run the benchmark from PowerShell

Use a disposable BioScope learner profile that has no saved first attempts. Do not use a student account. From `cloudflare/ai-exam-coach`:

```powershell
$env:BIOSCOPE_AI_EVAL_ENDPOINT = "https://bioscope-ai-exam-coach-eval.<account>.workers.dev"
$env:BIOSCOPE_AI_EVAL_TEST_LEARNER = "YES"
$env:BIOSCOPE_AI_EVAL_CONFIRM = "RUN_WITH_DISPOSABLE_TEST_LEARNER"
$secureToken = Read-Host "Access token van het tijdelijke BioScope-testaccount" -AsSecureString
$tokenPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
$secureRunnerKey = Read-Host "Private evaluatiesleutel" -AsSecureString
$runnerPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureRunnerKey)
try {
  $env:BIOSCOPE_AI_EVAL_ACCESS_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($tokenPtr)
  $env:BIOSCOPE_AI_EVAL_RUNNER_SECRET = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($runnerPtr)
  npm run evaluate:model
}
finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($tokenPtr)
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($runnerPtr)
  Remove-Item Env:BIOSCOPE_AI_EVAL_ACCESS_TOKEN -ErrorAction SilentlyContinue
  Remove-Item Env:BIOSCOPE_AI_EVAL_RUNNER_SECRET -ErrorAction SilentlyContinue
}
```

The runner repeats each case twice, respects the minimum request interval and stops on a non-retryable limit or service error. The result file path is printed when finished. Reviewers must score every response independently; schema tests and successful HTTP responses are not a model-quality pass. Keep the Worker on the Free plan and do not enable paid billing.

### Create and score two independent reviews

After the runner has produced a local result file, create the review form:

```powershell
npm run review:model -- template "C:\pad\naar\bioscope-ai-model-evaluation-<datum>.json" "C:\pad\naar\bioscope-ai-model-review.json"
```

Have two reviewers assess every one of the eighteen outputs independently. For each output, both reviewers must score five dimensions from 0 to 2: source fidelity, biological accuracy, requested help type, assessment fidelity and language. Record any critical error in `hardFailures`; do not leave a score blank or treat an uncertain response as automatically correct.

After the review file has been completed:

```powershell
npm run review:model -- score "C:\pad\naar\bioscope-ai-model-evaluation-<datum>.json" "C:\pad\naar\bioscope-ai-model-review.json" "C:\pad\naar\bioscope-ai-model-review-result.json"
```

The scorer returns `passed` only when both reviewers scored every model answer at least 8/10 and no hard failures were recorded. A missing review, invalid score or hard failure blocks the gate. The result file is a review record, not an automatic permission to activate the student-facing feature.


## Before enabling

1. Apply and test the Supabase migration in a non-production environment.
2. Review individual question bundles and add only verified source fingerprints to `ai-exam-bundles/reviewed-question-ids.json`.
3. Run the benchmark in `ai-exam-bundles/model-evaluation-cases.json` against real model output. It covers havo/vwo, all three question types and official CV amendments. The benchmark is currently `not_run`; schema tests do not count as a model-quality pass. Require two reviewers, at least 8/10 per case and no hard failures before enabling students.
4. Review the student warning and privacy handling.
5. Confirm the Cloudflare account remains on Workers Free and that the AI free quota is not exceeded.
6. Only then change the Worker and browser feature flags. This repository does not enable them automatically.

## Local checks

```sh
npm install
npm test
npx wrangler deploy --dry-run
```
