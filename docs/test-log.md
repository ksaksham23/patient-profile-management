# Test log

Local and live results are kept apart. Only tests that were actually run have a result.

| Environment | Detail |
| --- | --- |
| Last local run | 25 December 2026, 18:14 to 18:17 (Nepal time) |
| Computer | macOS, Python 3.12, Chrome 149 |
| Databases | SQLite and PostgreSQL 16.15 in Docker |
| Data | Fictional only |

## 1. Local results

**Summary:** 44 of 44 API tests passed on SQLite and again on PostgreSQL. 21 of 21 browser checks passed.

### 1.1 API tests

Each test ran on both databases. Full output: [SQLite](test-results/pytest-sqlite.txt), [PostgreSQL](test-results/pytest-postgresql.txt).

| ID | Test | Cases | Expected | Actual | Result |
| --- | --- | --- | --- | --- | --- |
| A1 | Sign in with valid details | 1 | 200 and a token that works for 60 minutes | As expected | Pass |
| A2 | Wrong email compared with wrong password | 1 | Same 401 response for both | As expected | Pass |
| A3 | Invalid sign-in request | 1 | 422 that does not repeat the password | As expected | Pass |
| A4 | Private routes without a token | 9 | 401 on every route | As expected | Pass |
| A5 | Expired, forged, unsigned, malformed and unknown-user tokens | 1 | 401 for each | As expected | Pass |
| A6 | Administrator creates an account | 1 | 201; password stored only as an Argon2id hash | As expected | Pass |
| A7 | Clinician creates an account | 1 | 403 | As expected | Pass |
| A8 | Duplicate account email | 1 | 409 | As expected | Pass |
| A9 | Short password or unknown role | 2 | 422 naming the field | As expected | Pass |
| A10 | Create, read and update a patient | 1 | Changes are saved | As expected | Pass |
| A11 | Create with a duplicate MRN in different case | 1 | 409 | As expected | Pass |
| A12 | Change an MRN to one already in use | 1 | 409, original MRN kept | As expected | Pass |
| A13 | Invalid patient fields, including a future birth date | 6 | 422 naming the field | As expected | Pass |
| A14 | Update with missing fields | 1 | 422 | As expected | Pass |
| A15 | Blank optional fields | 1 | Saved as empty values | As expected | Pass |
| A16 | Unknown patient on every patient route | 1 | 404 | As expected | Pass |
| A17 | Patient ID too large for the database | 1 | 422, not a server error | As expected | Pass |
| A18 | Search and pagination | 1 | Case ignored, `%` treated as text, correct totals | As expected | Pass |
| A19 | Note order, author and time | 1 | Oldest first; forged author and time ignored | As expected | Pass |
| A20 | Blank note | 1 | 422 | As expected | Pass |
| A21 | Edit or delete a note | 1 | No such route (404 or 405) | As expected | Pass |
| A22 | Clinician archives a patient | 1 | 403, patient unchanged | As expected | Pass |
| A23 | Administrator archives a patient | 1 | 204; hidden from the API; notes kept; MRN stays reserved | As expected | Pass |
| A24 | Audit trail | 1 | Every action recorded, no clinical text, administrators only | As expected | Pass |
| A25 | Refused change | 1 | No audit row written | As expected | Pass |
| A26 | Health check | 1 | 200, database `ok` | As expected | Pass |
| A27 | Health check with the database unreachable (simulated) | 1 | 503 | As expected | Pass |
| A28 | Requests from another website | 1 | Only the client's origin is allowed | As expected | Pass |
| A29 | Request log | 1 | ID matches the response; search text absent | As expected | Pass |
| A30 | Run the seed script twice | 1 | No duplicates | As expected | Pass |

### 1.2 Browser checks

A script operated the real client in Chrome against the local service and SQLite.

| ID | Check | Expected | Result |
| --- | --- | --- | --- |
| B1 | Wrong password | Error shown | Pass |
| B2 | Clinician signs in | Patient list shown | Pass |
| B3 | Search by name | List narrows to matches | Pass |
| B4 | Search without matches | Explanatory message shown | Pass |
| B5 | Submit an empty patient form | Required fields are marked | Pass |
| B6 | Save a duplicate MRN | Error on the MRN field, typed data kept | Pass |
| B7 | Save a new patient | Confirmation names the MRN | Pass |
| B8 | HTML entered as a patient name | Shown as text and not run | Pass |
| B9 | Clinician opens a patient | No Archive button | Pass |
| B10 | Add two notes | Shown oldest first | Pass |
| B11 | Edit a patient | New values shown | Pass |
| B12 | Clinician opens the Add staff address | Redirected to the patient list | Pass |
| B13 | Sign out | Session removed | Pass |
| B14 | Create staff with a duplicate email | Error on the email field | Pass |
| B15 | Administrator opens the access history | Actions listed | Pass |
| B16 | Administrator archives a patient | Confirmation required, then removed from the list | Pass |
| B17 | Open an archived patient | "Patient not found" | Pass |
| B18 | Use an invalid session | Returned to sign-in with a reason | Pass |
| B19 | Service unreachable (simulated) | Clear message shown | Pass |
| B20 | Move between screens | Keyboard focus moves to the new screen | Pass |
| B21 | Four screens in a 500-pixel window | No sideways scrolling | Pass |

## 2. Defects and observations

| ID | Found | Problem | Cause | Action | Status |
| --- | --- | --- | --- | --- | --- |
| D1 | 24 Dec, browser check | Keyboard focus was lost whenever the screen changed | The client replaced the page content without moving focus | `client/js/app.js` now focuses the new screen | Fixed; B20 passes |
| O1 | 24 Dec, screenshot | The note Summary field had focus once when a profile opened | Not found. Tracing showed no application code setting focus | Rechecked by tracing | Not reproduced |
| O2 | 24 Dec, test setup | The first PostgreSQL run timed out before any test started | The `postgres:16-alpine` image download stalled | Changed to the `postgres:16` image already installed | Resolved; not an application defect |

## 3. Live results

Results from the AWS system only. L1, L5, L6 and L8 to L11 were run by script against the live API. L2, L3, L4 and L7 are run by hand in the live web client.

| ID | Test | Expected | Actual | Date | Result |
| --- | --- | --- | --- | --- | --- |
| L1 | `GET /health` on the live URL | 200, database `ok` | 200, database `ok` | 26 Dec | Pass |
| L2 | Live client signs in and lists patients | Patient list shown | | | Not run |
| L3 | Create and edit a patient | Values remain after a reload | | | Not run |
| L4 | Duplicate MRN | Refused with a message | | | Not run |
| L5 | Clinician archive request | 403 | 403 | 26 Dec | Pass |
| L6 | Administrator archives a patient | Removed from search | 204, and the patient total returned from 6 to 5 | 26 Dec | Pass |
| L7 | Add visit notes | Shown oldest first | | | Not run |
| L8 | Restart the app server | Data is kept | A patient created before the restart was found after it | 26 Dec | Pass |
| L9 | Match a request ID to a service log entry | Same ID in both | `de1d580a6d31` in the response header and in the service log | 26 Dec | Pass |
| L10 | Response time of `/health`, at least 20 requests | Recorded | 25 requests: median 1473 ms, p95 2232 ms | 26 Dec | Recorded |
| L11 | Response time of patient search, at least 20 requests | 95% within 1 second | 25 requests: p95 2153 ms from Nepal. The server took 28 ms or less. The local connection averaged 443 ms per ping. | 26 Dec | **Target missed** from the client |

Timing data: `test-results/live-latency.txt`.

## 4. Not covered

- Many users at the same time
- Browsers other than Chrome
- Screen readers
- Independent security testing

## Clinic summary and patient filters, 27 December 2026 (local only)

| Check | Result |
| --- | --- |
| API tests, including 6 new ones in `tests/test_stats.py` | 51 of 51 passed on SQLite and on PostgreSQL |
| Administrator: summary totals before and after archiving one patient | Active 5 to 4, archived 0 to 1, visit notes 5 |
| Filters: allergies, blood group, both together, no match | Expected rows and empty message shown |
| Archived list | Shows the archived patient, without a profile link |
| Clinician | No Archived filter and no recent activity list |
| 375 px wide screen | No sideways scrolling |

Browser checks were run by script against a temporary local database. None of these have been run on the live site.

After the pull request review (27 December, local): 51 of 51 API tests passed on both databases. A scripted browser check confirmed that old rows clear when a filter changes, the empty message mentions filters, and a late 401 no longer redraws the sign-in form.
