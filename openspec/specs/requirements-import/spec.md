# requirements-import Specification

## Purpose

Loads software requirements from CSV and Excel files completely and correctly, so that every requirement can be traced to tests.

## Requirements

### Requirement: Supported file formats
The system SHALL import requirements from `.csv` files and from the first worksheet of `.xlsx` files.

#### Scenario: Equivalent CSV and Excel files
- **WHEN** the same requirement table is imported once as CSV and once as `.xlsx`
- **THEN** both imports return the same requirements in the same order

#### Scenario: Unsupported format
- **WHEN** a user imports a `.xls` or `.docx` file
- **THEN** the import fails with a message naming the supported formats

#### Scenario: Unreadable file
- **WHEN** the file does not exist or is not a valid workbook
- **THEN** the import fails with a message naming the file and the problem

### Requirement: Column mapping
The system SHALL require the columns `id`, `title` and `description`, and SHALL accept the optional columns `type`, `ASIL` and `component`. Header names are matched ignoring case and surrounding spaces, in any order.

#### Scenario: Headers differ in case and order
- **WHEN** the header row is `Title, ID , Description, asil`
- **THEN** each value is mapped to the correct field

#### Scenario: Required column missing
- **WHEN** the file has no `description` column
- **THEN** the import fails with a message naming the missing column

#### Scenario: Unknown column
- **WHEN** the file has an extra column `owner`
- **THEN** the import succeeds and returns a warning that `owner` was ignored

#### Scenario: Repeated column
- **WHEN** the header row contains both `id` and `ID`
- **THEN** the import fails with a message naming the repeated column

### Requirement: Row validation
The system SHALL reject a row whose `id`, `title` or `description` is empty, and a row whose `id` repeats an earlier one. Surrounding spaces are removed from values, and fully empty rows are skipped.

#### Scenario: Empty required value
- **WHEN** row 5 has an empty `title`
- **THEN** the error names row 5 and the field `title`

#### Scenario: Duplicate identifier
- **WHEN** rows 3 and 9 both have the id `BCM-001`
- **THEN** the error names the id and both rows

#### Scenario: Blank row
- **WHEN** a fully empty row lies between two requirements
- **THEN** both requirements are imported and no error is reported

#### Scenario: Numeric identifier from Excel
- **WHEN** an Excel `id` cell holds the number 101
- **THEN** the requirement id is `101`, not `101.0`

#### Scenario: More values than columns
- **WHEN** a CSV row has more values than the header, for example because of an unquoted comma
- **THEN** the import fails with an error naming the row, and no text is cut off silently

### Requirement: All-or-nothing import
The system SHALL return no requirements when any row is invalid, and SHALL report all invalid rows together. A file with a header but no requirement rows is also an error.

#### Scenario: Several invalid rows
- **WHEN** a file has errors in rows 4 and 7
- **THEN** the import fails, reports both rows and returns no requirements

#### Scenario: No requirements
- **WHEN** a file contains only a header row
- **THEN** the import fails with a message that no requirements were found

### Requirement: ASIL values
The system SHALL accept `QM`, `A`, `B`, `C`, `D` and ISO 26262 decomposition notation such as `B(D)`, ignoring case and an `ASIL` prefix. An empty value means not specified. Any other value is a row error.

#### Scenario: Prefixed value
- **WHEN** the value is `asil-b`
- **THEN** the requirement's ASIL is `B`

#### Scenario: Decomposed value
- **WHEN** the value is `ASIL B(D)`
- **THEN** the requirement's ASIL is `B(D)`

#### Scenario: Invalid value
- **WHEN** the value is `E`, or `D(B)`
- **THEN** the import fails with an error naming the row and the value

### Requirement: CSV encodings and delimiters
The system SHALL read UTF-8 CSV files, with or without a byte order mark, delimited by comma or semicolon.

#### Scenario: Semicolon-delimited export with units
- **WHEN** a semicolon-delimited file contains `-40 °C` in a description
- **THEN** the requirement is imported with that text unchanged

#### Scenario: Wrong encoding
- **WHEN** the file is not valid UTF-8
- **THEN** the import fails and tells the user to save the file as CSV UTF-8
