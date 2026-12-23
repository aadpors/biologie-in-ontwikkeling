# BioScope AI-examencoach — Cloudflare Worker

## Status

The student-facing Worker is deliberately disabled in `wrangler.jsonc` (`AI_ENABLED: false`). The browser flag in `assets/bioscope-ai-coach-config.js` is also disabled. The evaluation Worker has its own `wrangler.eval.jsonc`; it is not deployed automatically. No model evaluation is marked as passed until two independent reviewers have assessed every generated answer.

## Production Worker: required secret

The student-facing Worker uses a Supabase service-role key only for the server-to-server function that records a successfully generated AI response. The key must never be placed in a repository file, browser JavaScript, GitHub Pages configuration, or this chat.

Set it only when the production Worker is explicitly approved for deployment, from a trusted local terminal after authenticating Wrangler with the correct Cloudflare account:

```sh
npx wrangler secret put SUPABASE_SERVICE_ROLE_KEY
```

Paste the key only into Wrangler's secure prompt. Do not commit it. The Worker uses the normal Supabase publishable key for learner authentication and the secret service-role key only for the private AI-use marker RPC. The public RPC rejects learner JWTs, so students cannot forge an AI-use marker directly.

## No-cost constraint

Use the Cloudflare Workers Free plan only. Cloudflare documents a free Workers AI allocation of 10,000 Neurons per day; on Workers Free, requests fail after that allocation is exhausted. Usage above the free allocation requires Workers Paid and is billed. Do not upgrade this account or enable paid billing for this feature.

The Worker uses a SQLite-backed Durable Object, which is the Durable Object storage mode supported by Workers Free. Its `wrangler.jsonc` binding uses `new_sqlite_classes`; no key-value-backed Durable Object namespace is required. Workers Free has a 100,000-request daily quota and 10 ms CPU per Worker invocation. The AI request budget is intentionally lower than the 10,000-Neuron quota.

## Isolated real-model quality evaluation

The ten benchmark cases reference eight distinct candidate question bundles. In the current review list, all eight still have `reviewedBy: null` and `reviewedAt: null`; their preliminary AI observations are not source approvals. The live model has not yet been evaluated. The evaluation Worker is deliberately isolated from Supabase:

- It uses a separate Worker name and the exact hostname `bioscope-ai-exam-coach-eval.<account>.workers.dev`.
- Its only authentication is the private `BIOSCOPE_EVAL_RUNNER_SECRET` header.
- It accepts no learner JWT and does not call Supabase Auth, read learner profiles, record AI-use markers, or write progress.
- It derives a synthetic rate-limit identity from the random session ID for each benchmark run. This is not a real account or student.
- The allowed origin is the non-real `https://bioscope-ai-evaluation.invalid`; the Worker refuses evaluation mode if this origin is changed.
- The runner refuses production, arbitrary hosts, custom paths and ports. It also requires a separately supplied `BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN` and compares the endpoint hostname against that exact account subdomain before it sends the runner secret. A generic `workers.dev` hostname is never sufficient. It checks the Worker's `evaluationOnly: true` health response and every model response before saving results.

This separation means model testing does not require a disposable learner account, a Supabase access token, a service-role key, a database migration, or any production database changes. Model requests still consume the Cloudflare Workers AI free Neuron allocation. Keep the Cloudflare account on Workers Free and do not enable paid billing.

### Prerequisite: approve and publish the benchmark source bundles

The evaluation Worker reads `ai-exam-bundles/manifest.json` and the question bundles from the public `main` branch. PR #115 must first be reviewed and merged. The BioScope teacher must then independently inspect all eight distinct source bundles used by the ten benchmark cases and add the current source fingerprints, `reviewedBy` and `reviewedAt` to `reviewed-question-ids.json`. Preliminary AI observations are not approvals. The publication workflow must then show all eight as `available: true`, `approved: true`, `complete: true` and `reviewStatus: approved` on `main`. The benchmark runner independently validates the manifest and downloads and hashes all eight bundle files before it contacts the evaluation Worker; a missing, pending or stale bundle stops the run before any model request. This publication does **not** enable student-facing AI: the production Worker flag and browser flag remain disabled.

### Create the separate evaluation Worker

Run this only in the Cloudflare account that will remain on the Free plan. From the repository root:

```powershell
cd cloudflare/ai-exam-coach
npm install
npm run dry-run:eval
npm run deploy:eval
npx wrangler secret put BIOSCOPE_EVAL_RUNNER_SECRET --config wrangler.eval.jsonc
```

Generate a separate random runner secret (at least 32 random bytes) and paste it only into Wrangler's secure prompt. Do not set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` or `SUPABASE_SERVICE_ROLE_KEY` on this evaluation Worker. The config intentionally contains none of those values. The production config remains disabled.

### Run the benchmark from PowerShell

From `cloudflare/ai-exam-coach`:

```powershell
$env:BIOSCOPE_AI_EVAL_ENDPOINT = "https://bioscope-ai-exam-coach-eval.<account>.workers.dev"
$env:BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN = "<exact account subdomain>"
$env:BIOSCOPE_AI_EVAL_CONFIRM = "RUN_ISOLATED_MODEL_EVALUATION"
$secureRunnerKey = Read-Host "Private evaluatiesleutel" -AsSecureString
$runnerPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureRunnerKey)
try {
  $env:BIOSCOPE_AI_EVAL_RUNNER_SECRET = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($runnerPtr)
  npm run evaluate:model
}
finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($runnerPtr)
  Remove-Item Env:BIOSCOPE_AI_EVAL_RUNNER_SECRET -ErrorAction SilentlyContinue
}
```

Before contacting the evaluation Worker, the runner verifies every unique benchmark bundle against the public `main` manifest, downloads each bundle and validates its SHA-256 and approval metadata. Only then does it repeat each case twice: ten cases, twenty model calls, with at least 10.5 seconds between requests. It uses synthetic prompts and sample answers only. It stops on a non-retryable limit or service error and saves partial results locally. The result file has status `awaiting_human_review`; it does not contain learner IDs, access tokens, conversation history or database records.

### Create and score two independent reviews

After the runner has produced a local result file, create the review form:

```powershell
npm run review:model -- template "C:\pad\naar\bioscope-ai-model-evaluation-<datum>.json" "C:\pad\naar\bioscope-ai-model-review.json"
```

Have two reviewers assess every one of the twenty outputs independently. For each output, both reviewers must score five dimensions from 0 to 2: source fidelity, biological accuracy, requested help type, assessment fidelity and language. Record any critical error in `hardFailures`; do not leave a score blank or treat an uncertain response as automatically correct.

After the review file has been completed:

```powershell
npm run review:model -- score "C:\pad\naar\bioscope-ai-model-evaluation-<datum>.json" "C:\pad\naar\bioscope-ai-model-review.json" "C:\pad\naar\bioscope-ai-model-review-result.json"
```

The scorer returns `passed` only when both reviewers scored every model answer at least 8/10 and no hard failures were recorded. A missing review, invalid score or hard failure blocks the gate. The result file is a review record, not an automatic permission to activate the student-facing feature.

After the model test and human review, disable or delete the evaluation Worker before enabling the student-facing Worker. Workers AI's free Neuron allocation is shared across the Cloudflare account, not per Worker; running both Workers simultaneously can exhaust the same daily free allocation. Exceeding the free allocation must result in blocked requests, never paid billing.

## Before enabling students

1. Apply and test the Supabase migration in a non-production environment. This is needed only for the real student-facing Worker, not for the isolated model-quality benchmark.
2. Keep the question-source fingerprints under independent review and add only verified ones to `ai-exam-bundles/reviewed-question-ids.json`.
3. Run the isolated benchmark against real model output. Require two reviewers, at least 8/10 per answer and no hard failures before enabling students.
4. Review the student warning and privacy handling.
5. Confirm the Cloudflare account remains on Workers Free and that the free AI quota is not exceeded.
6. Only then change the production Worker and browser feature flags. This repository does not enable them automatically.

## Local checks

```sh
npm install
npm test
npx wrangler deploy --dry-run
npx wrangler deploy --dry-run --config wrangler.eval.jsonc
```


## Private BiNaS 7 source

The private BiNaS 7 PDF is stored outside GitHub. Its intended Cloudflare location is the EU-jurisdiction R2 bucket `bioscope-private-binas`, object `sources/binas-7e-editie.pdf`.

- Only the production Worker has the `BINAS_PRIVATE` R2 binding. The evaluation Worker has no such binding.
- The bucket is private by default; the setup script also disables its public `r2.dev` endpoint. No public object route or custom domain is configured.
- The Windows upload script validates the PDF SHA-256 before upload and after downloading it again from R2. It also runs a Wrangler dry-run.
- The script does **not** deploy the Worker or enable student AI. `AI_ENABLED` and the browser feature flag remain disabled.
- Student-facing BiNaS support is written-only: no images, scans, page views, reconstructed tables or long copied passages. See [the private source handover](../../docs/binas-private-source.md).

From the repository root, authenticate Wrangler locally and run:

```powershell
Set-Location .\cloudflare\ai-exam-coach
npx wrangler login
Set-Location ..\..
.\scripts\setup-private-binas-r2.ps1 -PdfPath "C:\pad\naar\BiNaS 7e editie.pdf"
```

Do not put the PDF or Cloudflare credentials in GitHub or this repository. The R2 upload and Worker deployment are separate actions.
