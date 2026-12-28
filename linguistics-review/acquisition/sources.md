# Public search and retrieval tools

Use the appropriate service or a supplied export. The optional [Python helper](sources.py) uses the standard library, makes bounded public requests and needs no API key. Commands below assume its directory as the working directory. Replace sample paths with a project outside the plugin. Never pass passwords, access tokens or signed links. Keep raw exports and downloaded publications private to the project.

## Capture one search run

Translate the search strategy to each service. Replace the uppercase arguments with the actual query, destination, run identifier and limits. Choose a separate run identifier for each search.

```text
python sources.py search epmc "QUERY" PROJECT/index --id RUN_ID --rows ROWS --pages PAGES
python sources.py search crossref "QUERY" PROJECT/metadata --id RUN_ID --field FIELD --filter FILTER --rows ROWS --pages PAGES
```

Use [Europe PMC field syntax](https://europepmc.org/searchsyntax) inside the expression. It is useful for the parts of linguistics represented in that collection. The helper requests core records. For [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), choose `query.bibliographic` (default), `query.title`, `query.author` or `query` and service filters. It is a metadata search. Its result ranking does not implement the logic of every bibliographic database. Use a DOI or the publisher's record to verify individual results. Check other specialist sources separately.

Choose a new folder and run ID each time. The default is one page of 100. Set the ceiling deliberately. The script saves each original JSON response, a UTF-8 CSV and a portable run log named `searches.json`. It uses provider cursors and sequential requests. See [Crossref pagination guidance](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/).

- Exit 0 means that the imported count reached the reported total for this run. Check the query and the relevance of the results separately.
- Exit 2 means incomplete or unavailable. Inspect the recorded reason and the raw pages. Keep any good rows. On rate limits observe the provider's waiting period. When needed, rerun with adequate coverage or documented disjoint ranges. Retain the abandoned pilot outside the final counts when replaced in full. Never sum two overlapping captures as distinct works.
- Exit 1 signals a command, access or file problem. Inspect partial files before retrying in a fresh destination.

For other databases, use their permitted search interfaces and save the actual strategy and original export. The [selection record](selection.md) accepts multiple run logs. A provider that has not been searched is a coverage issue even when another index returns similar work.

## Obtain one open full text

Use an authorized public HTTPS link to a direct PDF or JATS XML file. For an open Europe PMC article the helper accepts a PMCID and requests the full-text XML.

```text
python sources.py fetch PMCID PROJECT/files/REPORT.xml --doi DOI
python sources.py fetch "PDF_URL" PROJECT/files/REPORT.pdf
```

Use the DOI option with XML. The helper checks the identifier in the article metadata and looks for an article body. For PDFs it checks the container and end marker. It rejects a sign-in page, failed HTTP status or existing destination. This is initial triage. Inspect the document, tables and any separately hosted material before recording verification. Use an authorized interactive browser for sign-in or an alternate route after a failed request. A failed fetch does not change the register. Record the attempt against the correct report and component.
