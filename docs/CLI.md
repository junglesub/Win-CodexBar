# CodexBar CLI (Windows)

Windows rewrite of upstream `docs/cli.md` for the **`codexbar`** binary built from `rust/`.
Upstream install paths (`/Applications`, Homebrew, Sparkle-bundled Helpers) do **not** apply.

## Install / build

```powershell
# From repo root
cargo build -p codexbar --release
# Binary: target\release\codexbar.exe  (or target\<triple>\release\ under some setups)

cargo run -p codexbar -- --help
```

Release installers may place CLI next to the desktop app; for development, run the cargo-built `codexbar.exe` or put it on `PATH` yourself. There is no “Preferences → Install CLI” symlink flow like macOS.

## Configuration

CLI and desktop app share the same Windows config directory (see [CONFIGURATION.md](./CONFIGURATION.md)):

- Settings: `%AppData%\Roaming\CodexBar\settings.json`
- Manual cookies / API keys / token accounts: sibling files under that folder

```powershell
codexbar config path
codexbar config validate
codexbar config dump
```

## Commands (current)

Top-level (from `codexbar --help`):

| Command | Purpose |
|---------|---------|
| `usage` | Print usage from enabled providers (default-style workflow; also global `-p` / `-f`) |
| `cost` | Local token cost usage (Claude + Codex session scans; no web required for those) |
| `guard` | Gate automation on remaining quota for one provider |
| `diagnose` | Export safe provider diagnostics as JSON |
| `sessions` | List or focus local / SSH agent sessions |
| `serve` | HTTP JSON/dashboard server with optional Prometheus metrics |
| `autostart` | Manage Windows boot auto-start |
| `account` | Token accounts for providers |
| `config` | validate / dump / providers / enable / disable / set-api-key / path |
| `hooks` | List, enable, disable, test, or watch external hooks |

### Usage

```powershell
codexbar usage
codexbar usage -p claude -f json --pretty
codexbar usage -p all --status
codexbar usage --source auto   # auto | web | cli | oauth
codexbar usage --brief
```

Global-style flags (also on root help): `-p/--provider`, `-f/--format`, `--json`, `--pretty`, `--status`, `--all-accounts`, `--account`, `--no-credits`, `--source`, `--web-timeout`, `--brief`.

Text output prints a `Pace:` line (stage + expected-vs-actual + reset outlook) under every lane with usable timing — 5h, weekly, and monthly. JSON output carries `pace.primary` / `pace.secondary` / `pace.tertiary` with the same per-lane data (personal-only: upstream parity is primary/secondary only).

### Cost

```powershell
codexbar cost
codexbar cost -p codex -f json --pretty
codexbar cost -p codex --remote user@mac-host
codexbar cost -p codex --format json --summary-only --provider-native-only --days 30
```

Claude/Codex costs come from local session logs. Antigravity exposes local **token history only** through `cost`; dollar cost remains unknown rather than becoming a false `$0`. Other providers may differ; do not assume upstream Cursor dashboard cost behavior unless implemented in this tree.

`--remote` adds one separate native Codex report fetched through non-interactive SSH; overlapping local and remote histories are never combined. `--summary-only` emits the versioned, path-free JSON contract used by the remote comparison and accepts only `--provider codex --format json`. Both modes reject session grouping and other provider selections.

Codex local-history scans use a 60-second scanner-side debounce for ordinary disk-cache reads. This is separate from the desktop provider refresh setting. With Adaptive refresh off, **Manual** (`refresh_interval_secs = 0`) disables the recurring desktop refresh timer, but it does not forbid startup/stale-aware reads, explicit refreshes, or pending Codex catch-up scans. Low Power Mode floors recurring automatic refreshes to 30 minutes; explicit/manual work remains immediate.

### Guard

```powershell
codexbar guard -p claude --min-remaining 10 --window session
codexbar guard -p codex --json --pretty --fail-open
```

Exit codes (stable intent): `0` ok, `1` below threshold, usage errors for bad args, unavailable when quota cannot be checked (`--fail-open` turns unavailable into `0`).

### Serve

```powershell
codexbar serve --port 8080
# Non-loopback binds need a dashboard token and --allow-plain-http (cleartext bearer).
# Prefer: $env:CODEXBAR_DASHBOARD_TOKEN = '...'
```

Typical endpoints: `/health`, `/usage`, `/cost`, and `/dashboard/v1/snapshot`. Loopback default keeps local use simple; treat non-loopback as a threat-model choice because the token for protected requests crosses the network over HTTP.

The desktop app can run the same server for you from Settings > Advanced > HTTP server, without a console window. See [CONFIGURATION.md](./CONFIGURATION.md#advanced).

| Route | What it returns |
| --- | --- |
| `/` | The dashboard page. |
| `/health` | Health check. |
| `/usage` | Usage JSON. Without a `provider` query, it follows the enabled providers like a plain `codexbar usage`. |
| `/cost` | Cost JSON. Defaults to Claude. |
| `/dashboard/v1/snapshot` | The stable dashboard-v1 JSON snapshot. |
| `/metrics` | Prometheus text, only with `--metrics`. Otherwise `404`. |
| `/icons/<name>.svg` | Embedded provider icons. No auth. |

`/usage` fetches the selected providers at the same time. A successful row carries the same optional `pace` object as `usage --json` (`primary` and `secondary`, each with `stage`, `deltaPercent`, `expectedUsedPercent` and `willLastToReset`, following the weekly work-days setting). It is left out when neither window has a pace. Error rows carry the same `errorKind` and `signInUrl` as `usage --json`.

`--refresh-interval` sets how many seconds the dashboard snapshot is cached. Default 60.

`--identity redacted|full` sets how much account identity the snapshot shows. Without it, each request follows the app's Hide Personal Info setting.

`--all-accounts` adds an `accounts` list to the dashboard snapshot for each provider that has configured token accounts. Each account is fetched with its own credential, through the same source routing the desktop app uses when that account is selected; it never falls back to another login on the machine. The provider's top-level row shows the active account, so that account is fetched only once. Account ids have the form `token:<uuid>`. Claude keeps its existing account section. `/usage` doesn't change, and `/metrics` keeps one series per provider, taken from the top-level row.

How much identity the expanded snapshot shows depends on `--identity`:

| `--identity` | Account labels | Emails and other identity | Error text |
| --- | --- | --- | --- |
| not set | `Account 1`, `Account 2` ... | hidden | `Account usage unavailable`, `Account list unavailable` |
| `redacted` | `Account 1`, `Account 2` ... | redacted, as without `--all-accounts` | `Account usage unavailable`, `Account list unavailable` |
| `full` | the labels you gave the accounts | shown | the real error |

These rules cover Claude's account rows too. If an account's fetch fails before it produces a row, the provider reports `Account list incomplete`.

Providers are fetched at the same time, and so are their account lists, all under the build's 75-second deadline. Within one provider, up to three accounts are fetched at once, and a slow account doesn't hold back the ones queued after it. Neuralwatt is the exception: its quota endpoint allows one request per second, so its accounts are fetched one after another with a one-second pause between them. An account that is still waiting when the deadline passes becomes a timeout row, and every timeout row reports the 75-second build budget. Claude's account rows are not under the shared deadline: each Claude account gets its own 75-second timeout.

```powershell
codexbar serve --all-accounts
codexbar serve --all-accounts --identity full
```

Windows differences: upstream also lists visible Codex managed profiles; Windows lists only configured token accounts. Upstream fetches each provider's accounts one at a time; Windows fetches up to three at once, unless the provider needs a pause between accounts.

### Provider icons

The dashboard shows each provider's brand icon from the embedded `/icons/` route. The icons are copies of the upstream `ProviderIcon-*.svg` files. #828 added icons for ClawRouter, IBM Bob, Langdock, LithosAI, MuseAI, Synthetic and WorkBuddy. A provider with no embedded icon shows a neutral dot. Icons that use `currentColor` render dark inside the page's `<img>` tags, as upstream does.

### Usage display control

The dashboard page has a "Usage display" control with Follow server, Used and Remaining. Follow server uses `host.usageBarsShowUsed` from the snapshot. The other two override it for this browser only, stored in `localStorage` under `codexbar.dashboard.usageDisplay`. Changing it re-renders the cached snapshot without fetching again. Bar colour always follows consumption, whichever value is shown: 70% used warns and 90% used is full.

### Request timeout

```powershell
codexbar serve --request-timeout 30
```

`--request-timeout <seconds>` limits `/usage` and `/cost`.

- A provider still running at 0.8 of the timeout becomes a row such as `{"provider":"claude","error":"claude usage timed out","errorKind":"timeout"}`. For `/cost` the error is `codex cost refresh timed out`.
- A request that runs past the whole timeout gets `504` with `{"error":"request timed out"}`.
- The fetch behind a timed-out row keeps running. The next request for that provider joins it instead of starting another. At most eight fetches or scans run at once.
- Finished results are not cached, so the first request after a fetch completes starts a new one.

The default, `0`, waits for every provider. Values are capped at 86400. A negative value fails with `--request-timeout must be zero or greater.` Upstream defaults to 30 seconds and serves late results from a response cache. This port has no such cache, so the timeout is opt-in.

### Prometheus metrics

```powershell
$env:CODEXBAR_DASHBOARD_TOKEN = 'replace-with-a-long-random-token'
codexbar serve --metrics --port 8080
curl.exe -H "Authorization: Bearer $env:CODEXBAR_DASHBOARD_TOKEN" http://127.0.0.1:8080/metrics
```

The metrics contract exports collection health for every enabled, known provider. The only provider label is its bounded canonical CLI slug, for example `codexbar_provider_up{provider="claude"}`; disabled providers are absent, and an ordinary provider fetch failure does not suppress healthy provider series. Quota semantics are currently exported only for Codex through fixed `session`, `weekly`, `monthly`, and `code_review` metric families. Used and remaining values are ratios from `0` to `1`, with no dynamic window label. Available local Codex cost estimates are also exported.

Unknown, informational, non-finite, and dynamic additional-limit values are omitted instead of being inferred or replaced with sentinels. Account identity, display labels, source names, free-form provider errors, and version strings are not exposed. Consumers should alert on provider health, snapshot staleness, and quota values together.

### Config

```powershell
codexbar config providers
codexbar config enable -p cursor
codexbar config disable -p cursor
printf '%s' $env:OPENROUTER_API_KEY | codexbar config set-api-key -p openrouter --stdin
codexbar config validate
```

`enable` / `disable` persist settings. `usage -p <id>` is a one-shot override and does not by itself toggle enabled state the same way.

| Subcommand | What it does |
| --- | --- |
| `validate` | Checks the configuration files. |
| `dump` | Prints the configuration. Secrets are redacted. |
| `providers` | Lists providers and whether each is enabled. |
| `enable`, `disable` | Turns a provider on or off and saves the setting. |
| `set-source` | Saves a provider's usage source (`--source auto\|web\|cli\|oauth`) without changing whether it is enabled. `auto` returns to the default. |
| `set-api-key` | Stores a provider API key. `--stdin` reads it from stdin. `--no-enable` stores it without enabling the provider. |
| `set-cookie` | Stores a manual cookie header (`--cookie <header>` or `--stdin`) and selects the Manual cookie source. `--no-enable` stores it without enabling the provider. Only providers with a cookie lane are accepted. The header is trimmed, must be one line, and is never printed. |
| `clear-credential` | Removes the stored API key and manual cookie for a provider. `--api-key` or `--cookie` narrows it to one. Enablement, cookie and usage sources, and token accounts stay as they are, so Manual stays selected after a cookie is cleared. Nothing is written when nothing was stored. |
| `login` | Signs in to GitHub Copilot with GitHub's device-code flow, or to Grok and Kiro through their own CLIs. Other providers are rejected. See [Sign in from the CLI](#sign-in-from-the-cli). |
| `path` | Shows the configuration file paths. |
| `preferences export`, `preferences import` | Exports or imports portable preferences. See [CONFIGURATION.md](./CONFIGURATION.md#portable-preferences). |
| `claude-code-credentials` | `allow`, `deny` or `status`. |

`enable`, `disable`, `set-source`, `set-api-key`, `set-cookie` and `clear-credential` take the provider as a positional name or with `-p`/`--provider`. `usage -p <id>` is a one-off choice and doesn't change the enabled list.

`config providers`, `enable`, `disable`, `set-source`, `set-cookie`, `clear-credential` and `claude-code-credentials` accept `--format text|json`, `--json` and `--pretty`. Their JSON matches upstream:

- `config providers` prints one `{provider, displayName, enabled, defaultEnabled, authentication}` object per provider. `authentication.supportsConfigAPIKey` is true for the providers `config set-api-key` accepts. Retired providers (`kimik2`, `crossmodel`) are listed only while enabled, like in Settings. They still resolve by name, for example `--provider kimik2`.
- `config enable` and `config disable` print `{provider, displayName, enabled, configPath}`.
- `config set-source` prints `{provider, displayName, enabled, source, configPath}`.
- `config set-cookie` prints `{provider, enabled, configPath}`.
- `config clear-credential` prints `{provider, cleared, configPath}`, where `cleared` lists `apiKey` and/or `cookieHeader`.
- `config claude-code-credentials allow|deny|status` prints `{allowed, configPath}`.

`set-source` writes the same per-provider usage source as the Settings > Providers source picker. It checks the source against what that provider supports, so `codexbar config set-source codex --source web` fails with `Source web is not supported for codex. Supported sources: auto, cli, oauth.` Upstream also accepts `api`. This port has no separate API source; API-key providers use `oauth` for their token lane.

`claude-code-credentials` controls whether CodexBar may read and refresh Claude Code's own OAuth credentials (`~/.claude/.credentials.json` or Windows Credential Manager). It is the same choice as the desktop setting, and it is off by default. While it is off, Claude Auto falls back to CLI usage, which has less detail. `allow` and `deny` save the choice. `status` only reports it.

`config preferences import` changes the saved settings. Restart a running CodexBar afterwards.

### Sign in from the CLI

```powershell
codexbar config login --provider copilot
codexbar config login --provider grok
codexbar config login --provider kiro --json
```

`config login` supports three providers: `copilot`, `grok` and `kiro`. The output and exit codes are the same for all three. Each provider's own sign-in differs, as described below.

#### GitHub Copilot

`config login --provider copilot` starts GitHub's device-code flow. It prints the verification URL and a one-time code, then waits while you approve the code in your browser. The code expires after the lifetime GitHub returns, and the command stops when it does.

Text output is two lines and then a confirmation:

```text
https://github.com/login/device
ABCD-1234
Connected
```

The token is never printed. Once you approve the code, the account is saved the same way the desktop app's Copilot sign-in saves it. The account is matched by GitHub identity, so signing in again updates the existing account instead of adding a second one. Its label is the GitHub login, with the plan in brackets when GitHub reports one.

A successful login also turns the Copilot provider on in settings, as the macOS app does. The desktop app's sign-in does not change the enabled state, so enable Copilot there yourself if you use that path.

#### Grok

`config login --provider grok` runs `grok login --oauth` from Grok Build, the same sign-in the desktop app's Grok account add uses. Grok opens the browser itself, so the CLI prints only `Waiting for the browser sign-in to finish.` (in JSON, an `authorization_pending` line with no URL). Grok's own output is not shown. The sign-in waits up to 5 minutes.

Once the sign-in finishes, the account is saved to CodexBar's Grok accounts the same way the desktop app saves it. Then the Grok provider is turned on. If the Grok CLI is not installed, the command exits with `8`. Set `CODEXBAR_GROK_CLI_PATH` to a `grok` executable to use that file; the variable is used only when it names an existing file.

#### Kiro

`config login --provider kiro` runs `kiro-cli login`. The command first prints `Waiting for the browser sign-in to finish.` (in JSON, an `authorization_pending` line with no URL). kiro-cli then prints a sign-in link and opens the browser. The link is printed as soon as the CLI shows it: on its own line in text mode, or as a second `authorization_pending` line with `verificationURI` in JSON mode. The sign-in waits up to 120 seconds, the same as the desktop sign-in.

kiro-cli keeps the credential itself. CodexBar does not copy it into its own store. A zero exit code therefore means kiro-cli reported a successful sign-in. Then the Kiro provider is turned on. If kiro-cli is not installed, the command exits with `8`. `CODEXBAR_KIRO_CLI_PATH` selects a specific `kiro-cli` executable, as it does for usage.

#### JSON events

`--json` prints one JSON object per line, using upstream's field names:

| Line | Shape |
| --- | --- |
| Code issued (Copilot) | `{"status":"authorization_pending","verificationURI":"https://github.com/login/device","userCode":"ABCD-1234","expiresIn":900}` |
| Kiro sign-in link | `{"status":"authorization_pending","verificationURI":"<link printed by kiro-cli>"}` |
| Waiting in the browser (Grok; also the first line for Kiro) | `{"status":"authorization_pending"}` |
| Approved and saved | `{"status":"authorized"}`. This line is written only after the credential is saved and the provider is enabled. |
| Cancelled (Ctrl-C) | `{"status":"cancelled"}` |
| Failed | `{"status":"failed","reason":"denied","error":"GitHub device login failed: Access denied by user"}`. `reason` is one of `denied`, `expired`, `cancelled`, `missing_binary` or `error`. The exit code table below maps each reason to its exit code. |

Text mode prints the URL and code for Copilot. Grok prints only `Waiting for the browser sign-in to finish.` Kiro prints that waiting line, then the sign-in URL once kiro-cli shows it. On success every provider prints `Connected`. Errors go to stderr as `Error: <message>`. Ctrl-C ends the login with `Error: Login cancelled.` and exit code `7`.

### Exit codes

| Exit code | Meaning | Final `--json` line |
| --- | --- | --- |
| `0` | Signed in. The credential is saved (Copilot and Grok) or kiro-cli reported success (Kiro), and the provider is enabled. | `{"status":"authorized"}` |
| `1` | Any other failure: network error, provider server error, or a settings or store write error. Usually nothing is saved. If only the settings write that enables the provider fails, the sign-in already finished and the error says so: `Signed in and saved the account, but could not enable Copilot` (or `Grok`), or `Signed in, but could not enable Kiro`. Running the login again updates that account. | `{"status":"failed","reason":"error",...}` |
| `5` | The user denied the request on GitHub (`access_denied`). Copilot only. Nothing is saved. | `{"status":"failed","reason":"denied",...}` |
| `6` | The sign-in expired before approval: the GitHub device code (`expired_token`), or the Grok or Kiro sign-in window ran out. Nothing is saved. | `{"status":"failed","reason":"expired",...}` |
| `7` | Stopped with Ctrl-C before the credential was saved. Nothing is saved. | `{"status":"cancelled"}` |
| `8` | The provider's CLI is not installed: `grok` (Grok) or `kiro-cli` (Kiro). Copilot never uses this code. Nothing is saved. | `{"status":"failed","reason":"missing_binary",...}` |
| `64` | Invalid arguments, including an unsupported `--provider`. No network call is made. | None; the error goes to stderr |

Only exit code `0` guarantees both that the sign-in finished and that the provider is enabled. For Kiro, kiro-cli keeps the credential, so `0` means kiro-cli reported a successful sign-in. Codes `5`, `6`, `7`, `8` and `64` mean nothing was saved; code `1` can follow a finished sign-in, as described above.

Polling follows the interval GitHub returns. Each `slow_down` response adds 5 seconds for the rest of the login. GitHub's `access_denied` and `expired_token` responses end the login with the friendly errors above, and nothing is saved.

Other providers fail before any network call: `Login is supported for copilot, grok and kiro. Use --provider copilot, grok or kiro.`

The Copilot login always signs in on github.com. This port has no GitHub Enterprise host option for the login flow, and the desktop app's sign-in behaves the same way.

For tests and proof runs, `CODEXBAR_GITHUB_BASE_URL` replaces both GitHub roots with one origin. The device-code requests (`/login/device/code`, `/login/oauth/access_token`) and the identity and usage requests (`/user`, `/copilot_internal/user`) all go there. Only `https://` URLs, or loopback `http://` URLs (`127.0.0.1`, `localhost`, `[::1]`), with no path, query or credentials are accepted. Anything else is ignored with a warning, and the default GitHub roots are used. The variable also applies to the desktop app's Copilot sign-in and usage fetches, so unset it for normal use.

### Separate config file (`CODEXBAR_CONFIG`)

```powershell
$env:CODEXBAR_CONFIG = 'D:\isolated\codexbar\settings.json'
codexbar config path
codexbar usage --json
```

`CODEXBAR_CONFIG` names the settings file this CLI process uses instead of `%APPDATA%\CodexBar\settings.json`.

- Surrounding whitespace is trimmed, and an empty value is ignored.
- A leading `~` becomes your home folder.
- A relative path is resolved from the current folder.

Upstream keeps provider keys, cookies and token accounts in that one file. This port keeps them in separate stores, so `api_keys.json`, `manual_cookies.json` and `token-accounts.json` are read from and written to the folder of the chosen file. Logs, caches and other app state stay in their default places.

Only the `codexbar` CLI reads the variable. The desktop app ignores it. With the variable set, the CLI also skips two desktop steps that loading settings normally runs: it doesn't sync the start-at-login registry entry, and it doesn't run the tray-default migration. `config path` lists the resulting paths and says when they come from `CODEXBAR_CONFIG`.

## Manage token accounts

```powershell
codexbar account list claude
codexbar account add zai --label Work --token <token>
codexbar account switch zai Work
codexbar account remove zai Work
```

`account switch` and `account remove` take an account label or ID. `--token` takes a token or cookie value, and the value ends up in your shell history. Settings > Providers can add token accounts without that.

## Run hooks

```powershell
codexbar hooks list --json
codexbar hooks test usage_updated --provider codex --json
codexbar hooks watch --provider codex --json
```

The opt-in `usage_updated` event is emitted after a successful refresh and
contains the primary and secondary quota usage, window durations, and reset
timestamps when available. Failed or superseded refreshes do not emit it.
The desktop refresh path emits it after publishing a current provider
snapshot; `hooks watch` emits it directly after `provider.fetch_usage`
succeeds, without publishing a snapshot. Repeated events for the same
provider account are limited to one per ten minutes; the private account
discriminator used for that limit is never sent to the hook payload or
environment.

### Sessions

```powershell
codexbar sessions
codexbar sessions --json --pretty
codexbar sessions --focus <session-id>
codexbar sessions --ssh-host user@host
```

### Cache / cookies

Browser cookie import for the app is documented in [COOKIES.md](./COOKIES.md). Prefer Settings → Providers → browser picker on Windows. Manual cookie paste is supported when DPAPI import fails or under WSL.

## Upstream differences (do not copy blindly)

- No Commander/Swift CLI product name `CodexBarCLI`
- No macOS Keychain cookie cache flags as primary docs
- No Homebrew Linux tarball install story as the default Windows path
- Cards / claude-swap–specific CLI behavior from upstream docs may be absent or different — trust `codexbar <cmd> --help` on this binary

## Related

- [CONFIGURATION.md](./CONFIGURATION.md)
- [PROVIDERS.md](./PROVIDERS.md)
- [BUILDING.md](./BUILDING.md)
