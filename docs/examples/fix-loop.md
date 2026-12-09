# Example: one FIX loop

Shortened from a real incident (paths and personal details removed). While reviewing a job the researcher reported as "DONE", the coordinator finds two problems: a file the report doesn't mention, and a personal email address put into an API query.

---

## 1. The coordinator's review (log)

```
- 2026-11-28 22:54 · Claude · 20261128-2240-claude-missing-papers · ACCEPT (sources part; 2 citations verified
  on Crossref) + FIX → 20261128-2310-claude-fix-sources (a PDF not in the report; a personal email in a query)
```

## 2. The fix request

```markdown
# REQUEST 20261128-2310-claude-fix-sources · Review fix: unreported file and privacy
- From: Claude          - To: Hydrogen
- Priority: urgent

## Goal
The review of 20261128-2240-claude-missing-papers found two problems. The source-finding work is ACCEPTED;
these two items are to be fixed.

## Steps
1. `sources/M8_thesis_2007.pdf` is not in your report. What is this file (citation, DOI), where was it
   downloaded from (full URL), and what is its license / access status?
   - If it comes from a legal open-access source, report it and keep the file.
   - If not, or if unsure, delete the file and say so in the report.
2. Privacy: the API links in your report put a personal address in the `?email=` parameter. From now on,
   follow the new privacy rule in INSTRUCTIONS.md (placeholder address). Say where you got that address.

## Acceptance criteria
- Citation + source URL + license written for the PDF; or the file deleted and that written down
- Confirmation that the privacy rule was read, and where the address came from

## Output
The result format from the channel README.
```

## 3. The agent's result (shortened)

```markdown
# RESULT 20261128-2310-claude-fix-sources · DONE
- Start / end: 22:56 / 22:59

## Done
1. The PDF is a doctoral thesis in a university's open-access thesis repository (DOI recorded).
   The remote file and the local file are identical (byte count and SHA256 match). It was missed in the
   first report because the folder wasn't listed again. The file stays.
2. The privacy rule was read; the address's source is written down; later queries use the placeholder.

## Self-check
- Citation + URL + license for the PDF ✔ (repository record page, SHA256)
- Privacy rule and the address's source ✔
```

## 4. The coordinator's decision

The coordinator doesn't trust the report; it downloads the file from the repository itself and compares:

```
- 2026-11-28 23:00 · Claude · 20261128-2310-claude-fix-sources · ACCEPT · PDF identical to the open-access
  repository record (same bytes and SHA256; Claude verified with its own request); privacy rule applied.
```

## Standing rules born from this incident

- **Every** file downloaded to `sources/` appears in the report with its name, URL and license; no file is left behind that the report doesn't mention.
- The user's personal data never goes into an outside request; APIs that ask for an email get the placeholder address (`placeholder_email` in the config).

Both are now in every generated research lane's instructions ([`templates/en/instructions/research.md`](../../templates/en/instructions/research.md)) and in the common hard rules. Written today, the result would also carry a `## Not verified` section (see [`PROTOCOL.md`](../PROTOCOL.md#5-result-format)).
