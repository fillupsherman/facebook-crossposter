# Daily Shares LPNO

`Daily Shares LPNO` is a small Python worker that fetches recent posts from Facebook Pages you follow, ranks them for relevance, and helps you repost selected content to your own Page.

## What it does

- Fetches recent posts from configured source Pages with the Facebook Graph API
- Filters and scores posts based on configured keywords
- Enriches selected copy with hashtags and mapped mentions
- Stores local state so the same posts are not processed repeatedly
- Includes review artifacts for Facebook App Review

## Repository layout

- `src/` - application code
- `config/config.example.yaml` - safe configuration template
- `docs/` - privacy policy, data deletion instructions, and app review notes
- `github_bundle/` - standalone copy of the review documents for upload elsewhere if needed
- `scripts/test_run.ps1` - dry-run helper
- `scripts/run_daily.ps1` - worker entry point

## Setup

1. Install Python 3.11+.
2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy the example config and fill in your own Facebook app and Page values:

   ```powershell
   Copy-Item .\config\config.example.yaml .\config\config.local.yaml
   ```

4. Edit `config\config.local.yaml` with your Page ID, app credentials, Page token, followed pages, and optional keyword and mention settings.

## Running

Dry run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\test_run.ps1
```

Daily worker:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_daily.ps1
```

## Facebook App Review assets

The repo includes the main review materials here:

- `docs/privacy_policy.html`
- `docs/data_deletion_instructions.html`
- `docs/app_review_justification.txt`
- `docs/screencast_script.txt`

If you publish this repository with GitHub Pages from the `docs/` folder, the expected public URLs will be:

- Privacy policy: `https://fillupsherman.github.io/facebook-crossposter/privacy_policy.html`
- Data deletion instructions: `https://fillupsherman.github.io/facebook-crossposter/data_deletion_instructions.html`

## Security notes

- Do not commit live tokens or app secrets.
- Keep your real config in `config\config.local.yaml`, which is ignored by git.
- If secrets were previously stored in versioned files, rotate them before using the published repository.
