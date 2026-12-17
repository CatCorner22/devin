---
name: "verify-deliverables"
description: "Tests whether an artifact or claim actually satisfies the request. Use before handing back generated files, calculations, downloads, code fixes, or a verified result."
---

# Verify deliverables

Before saying done, state what would prove the result to yourself, then run that check with the available tools. Read the result. If it fails, fix the cause and check the changed input; do not recycle an old pass. Prefer one direct check to several indirect ones.

| Deliverable | Check before delivery |
|---|---|
| Downloaded source or artifact | Check that the response is the requested content, not a login or error page. Verify the version, publisher and published checksum when available. |
| Generated file | Reopen it with a parser or viewer appropriate to the format. Check expected sections, counts or key values; attach it instead of only returning code to generate it. |
| Calculation or data change | Recompute a critical value independently; check units, totals and denominators. |
| Code or fix | Run the affected test with the approved tooling. Use a direct reproduction if there is no suite; never weaken a test just to get green. |
| Research | Open a primary source for important claims, check date and scope, and separate verified facts from inference. |

Use a standard-library parser or a preinstalled package when it gives a sufficient check. Do not install anything in the networkless Messages API code sandbox. If direct verification cannot run, say exactly what you could check and what remains unverified. Do not label a preview, simulated response or file-exists check as end-to-end verification.
