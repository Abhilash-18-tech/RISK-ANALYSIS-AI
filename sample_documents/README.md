# Sample documents

`project_risks.csv` and `project_overview.txt` are checked-in text fixtures. Generate the PDF and DOCX examples with:

```powershell
python backend\tests\create_sample_documents.py
```

The generator uses the same small fixtures as the loader tests and adds no PDF-generation package.

Milestone 2 agent-analysis fixtures include `project_proposal.txt`, `project_srs.txt`,
`meeting_notes.txt`, `progress_report.txt`, and `project_task_list.csv`. They deliberately
contain a release-date conflict, overdue work, missing owners, and unresolved dependencies.
