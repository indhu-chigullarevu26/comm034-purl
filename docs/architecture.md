# Purl on Azure

This diagram identifies the resources in rg-purl-study, UK South. The web route and timer share one Linux function app.

```mermaid
flowchart TD
    reader[Pattern editor] -->|HTTPS| http[Proofreader]
    subgraph compute [Flex Consumption]
        plan[FC1 plan] --> app[purl-95cee335f7]
        app --> http
        app --> timer[LibraryTransfer every eight hours]
    end
    subgraph storage [purl95cee335f7]
        table[(Patterns)]
        files[(warehouse)]
        deployment[deploymentpackage and runtime storage]
    end
    app -.-> id[stitch-purl-95cee335f7]
    id -.->|Blob Data Owner| files
    id -.->|Table Data Contributor| table
    id -.->|host storage roles| deployment
    http -->|SHA-256 profile request| table
    http -->|manual| batch[Normalise, compress, append]
    timer --> batch
    table -->|48 or fewer pending| batch
    batch -->|create only| files
    batch -->|mark transferred| table
    files -->|read partitions| sql[SQLite reporting query]
    sql --> http
```

The identity has three storage data roles at the account scope, including Storage Queue Data Contributor for the Functions host. The diagram groups those permissions by use. HTTPS is enforced. Storage shared keys and public blob access are disabled. The runtime can scale to 40 instances of 512 MiB, subject to regional capacity. Each instance accepts up to two concurrent HTTP requests. No always-ready allocation is configured.

[Azure Functions Flex Consumption](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan) · [Azure Tables](https://learn.microsoft.com/en-us/azure/storage/tables/table-storage-overview) · [Timer triggers](https://learn.microsoft.com/en-us/azure/azure-functions/functions-bindings-timer)
