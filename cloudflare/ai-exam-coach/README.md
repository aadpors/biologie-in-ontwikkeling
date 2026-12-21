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
