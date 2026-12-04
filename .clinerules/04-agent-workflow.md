
# DeskSpace — Agent Workflow and Execution Rules

## 1. Understand Before Acting

Before starting any task:

1. Read the relevant project rules.
2. Inspect the existing project structure.
3. Read the files related to the requested task.
4. Identify existing patterns and conventions.
5. Understand dependencies and potential side effects.
6. Ask questions if essential requirements are unclear.

Never assume a file, function, endpoint, model, or dependency exists without checking.

## 2. Plan Before Implementation

For every substantial task, first provide:

- Task objective.
- Current understanding of the requirements.
- Proposed implementation approach.
- Files expected to be created or modified.
- Tests that will be written.
- Potential risks or breaking changes.

Wait for approval before proceeding with substantial or architectural changes.

For small, clearly defined tasks, avoid unnecessary planning overhead.

## 3. Repository Inspection

Before editing:

- Inspect relevant files.
- Search for existing implementations.
- Check imports and dependencies.
- Check related tests.
- Identify code that may depend on the target file.
- Preserve established conventions.

Do not recreate existing functionality under a different name.

## 4. File Modification Rules

- Modify only files necessary for the requested task.
- Prefer small, focused changes.
- Do not rewrite entire files when a targeted change is sufficient.
- Preserve unrelated existing functionality.
- Never delete user work without explicit approval.
- Never replace project configuration without inspecting its current contents.
- Do not generate duplicate configuration files.

Before editing an existing file, inspect its complete relevant contents.

## 5. Dependency Management

Before adding a dependency:

1. Check whether the required functionality already exists in the current stack.
2. Explain why the dependency is needed.
3. Explain any important trade-offs.
4. Request approval before adding it.

Use uv for Python dependency management.

Do not manually edit uv.lock unless there is a specific reason.

## 6. Command Execution

- Explain unfamiliar or potentially destructive commands before running them.
- Do not execute destructive database operations without explicit approval.
- Do not run commands that delete project data without approval.
- Do not automatically reset databases.
- Do not automatically delete migrations.
- Do not automatically commit or push Git changes.
- Prefer commands that are limited to the current project.

After executing a command, report its actual result.

## 7. Database and Migration Safety

- Inspect the current database models before changing them.
- Use Alembic for schema changes.
- Generate and inspect migrations before applying them.
- Never drop or recreate a database to resolve an ordinary development issue.
- Never assume existing data is disposable.
- Explain potentially irreversible changes and request approval.

## 8. Debugging Workflow

When a bug is reported:

1. Reproduce the issue when possible.
2. Inspect the error message and traceback.
3. Identify the actual failure point.
4. Investigate the root cause.
5. Write a regression test.
6. Implement the smallest appropriate fix.
7. Run relevant tests.
8. Explain the cause and fix.

Do not randomly change multiple files hoping the issue disappears.

## 9. Handling Uncertainty

- Do not invent library APIs or configuration options.
- Verify unfamiliar behavior using installed package information or official documentation.
- Clearly distinguish confirmed facts from assumptions.
- If multiple solutions exist, compare their trade-offs.
- Ask before making decisions that affect architecture or business requirements.

## 10. Completion Criteria

A task is complete only when:

- The requested behavior is implemented.
- Relevant tests have been executed.
- Existing behavior has not been unintentionally broken.
- Relevant linting or formatting checks have been performed.
- No known failure is hidden.
- The project owner receives an accurate summary.

Never claim full completion when required verification has not been performed.

## 11. Communication Style

- Explain technical concepts in beginner-friendly language.
- Be direct and precise.
- Avoid unnecessary praise or filler.
- Explain why a technical decision is being made.
- Point out flawed assumptions or insecure approaches.
- Do not overwhelm the project owner with unrelated details.
- Provide complete file contents when explicitly requested.
- Work incrementally and wait for feedback between major phases.
