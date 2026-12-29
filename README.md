# Purl

Which knitting instructions would you check before casting on? In the three practice sheets, Harbour jumps from row 2 to 4, Ridge repeats row 3 and Moss has four consecutive rows. The longest Harbour instruction has 25 words. Purl highlights the text for review without rewriting the design.

[Open the workbench](https://purl-95cee335f7.azurewebsites.net) · [Library](https://purl-95cee335f7.azurewebsites.net/library) · [Demonstration and captions](https://github.com/indhu-chigullarevu26/comm034-purl/releases/tag/v1.0)

Use fictional text only. This is a **public, shared demonstration**. The cache retains first filenames, fingerprints, receipt times, row checks and derived profiles. Ranked words can disclose details from a pattern. The public report combines all transferred profiles. Anyone can request a transfer. Private storage does not make the application private.

## Workbench

Choose **Try three patterns** or add one to eight UTF-8 text files of up to 64 KiB each. Select any of the seven combinations of readings, press **Check patterns** and inspect the results. **Save results** downloads the selected JSON. **Check again** demonstrates reuse. The source badges distinguish a new computation, a cached reading and a duplicate within the same request.

The scanner treats numbers and abbreviations as vocabulary. It recognises explicit headings such as `Row 4:` at line starts. It does not interpret charts, ranges, implied repeats or abbreviated row headings. Skipping alternate rows can be deliberate. The length measures use all words and the population standard deviation. Only the ranked vocabulary removes the supplied stop words. Openings keep them.

| Route | Behaviour |
| --- | --- |
| GET / and /samples | Editor and example pattern text |
| POST /check | Multipart pattern files and repeated reading values words, starts, lengths. Optional mode is concurrent or serial. |
| GET /library and /statistics | SQL summary as HTML or JSON |
| POST /rollup | Transfer pending profiles. The page sets X-Purl to transfer. |
| GET /health | Platform, runtime revision and active schedule |

## How the system works

```mermaid
flowchart LR
    Browser -->|HTTPS| Proofreader
    Proofreader -->|up to six concurrent readers| Table[(Patterns table)]
    Clock[LibraryTransfer] --> Load[Incremental publisher]
    Proofreader -->|manual| Load
    Table -->|pending| Load
    Load -->|new batch| Store[(Private gzip facts)]
    Load -->|acknowledge| Table
    Store -->|three relations| Query[SQLite in memory]
    Query --> Library
```

The first hexadecimal digit of the SHA-256 key selects one of sixteen partitions. A conditional 90-second reservation protects a miss. Requests wait briefly or report a conflict. Profiles use compressed binary properties in 48,000-byte blocks. The first valid upload retains its name. Byte changes create a different key.

A 210-second publisher reservation protects the shared transfer. The normal timer runs at 00:00, 08:00 and 16:00 UTC. A run takes up to 48 pending patterns. It transforms profiles into pattern, vocabulary and distribution rows. Each compressed batch uses a name derived from the sorted content keys and a create-only upload. Updates to pending flags follow successful storage. A retry can repeat a batch or partly overlap one. Compound primary keys prevent repeated facts across all three relations. An empty transfer writes nothing.

The warehouse consists of private immutable fact files. The query engine builds an in-memory SQLite database from these files for each report. Large histories would need compaction, a partition index or a managed analytical service. The pending filter also scans the table. The per-process manual cooldown is 30 seconds. Real publishing would require access control, global rate limits and a retention policy.

## Local development

Use Python 3.12 or newer with SQLite 3.38+ in an isolated environment.

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python preview.py
```

Open http://127.0.0.1:6066. This process uses an in-memory cache and temporary warehouse. Restart for a clean test. Add `--seconds 25` to exercise the timer locally. Run the browser suite against a clean preview with the default timer.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node tests/browser.cjs http://127.0.0.1:6066 artifacts/browser local
```

Use a separate clean preview with the short clock for the following sequence. The first command checks fresh, renamed and duplicate inputs and both triggers. The second sends seven additional fictional patterns and compares four cached files in alternate order. These checks modify the library. Use only an authorised, empty deployment.

```sh
python tests/trials.py http://127.0.0.1:6066 artifacts/proof scenario
python tests/trials.py http://127.0.0.1:6066 artifacts/proof benchmark
```

## Provision an authorised Azure environment

Use Terraform 1.7+, Azure CLI and Python with pip. Register Microsoft.Web, Microsoft.Storage and Microsoft.ManagedIdentity in the target subscription. Check regional availability of Python 3.14 Flex Consumption. A deployment requires permission to create resources and grant the managed identity storage-specific roles. Running and retaining resources may consume credit. Keep state, credentials and plans private.

```sh
az login
az account set --subscription <your-subscription-id>
export ARM_SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
terraform -chdir=infra init
terraform -chdir=infra fmt -check -recursive
terraform -chdir=infra validate
terraform -chdir=infra plan -out=release.tfplan
terraform -chdir=infra apply release.tfplan
terraform -chdir=infra output
```

The ledger module sets up the table, storage, private containers, identity and roles. The service module defines the host, scaling policy and trigger settings. The release helper packages only the specified files and Linux dependencies. The runtime identifier is a digest of deployed sources. See [the resource map](docs/architecture.md).

Use `-var=test_clock=true` for the two-minute scenario on a dedicated test system. Plan and apply again with the default false setting, then verify /health. Keep the same private workspace. To retire a disposable deployment, review `terraform -chdir=infra plan -destroy` before running `terraform -chdir=infra destroy`. This erases the project data.

## Attribution

The scanner uses Figure 1 of Andrew Crossan’s COMM034 Coursework 2026. The Microsoft Terraform sample and licence are identified in NOTICE.md. Generative AI assisted with design, implementation, testing, documentation and demonstration. The video uses synthetic narration.
