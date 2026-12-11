# Forms

Use **Forms → New form** to create a draft. Add fields with unique lowercase keys and descriptive labels. Supported types are short text, long text, integer, decimal, date, boolean, and single selection. Fields can be required. Numeric fields support minimum/maximum; text supports maximum length; selections require an explicit allowed list.

Draft edits include an expected version counter. Publishing makes that version immutable at both API and database levels. **Create revision** copies the published configuration into a new draft with a higher version number. Existing submissions keep their original version.

Angular creates reactive controls from the published schema. Backend validation independently rejects unknown fields, missing required values, invalid types, non-finite numbers, invalid selections, invalid dates and range/length violations. Decimal form values are normalized as strings to preserve exactness in JSON. Configurable field definitions cannot contain executable JavaScript or Python.

Purchase requests have relational core fields (title, amount, currency, department, justification) and optional additional configurable fields. Core money is always validated and stored independently of form JSON.
