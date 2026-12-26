# Security

## What counts

A report is wanted for:

- a yes for an entry that isn't in the log, or for a log that isn't the beginning of the newer one;
- a head from a `Key` that this key didn't sign, or with another size, root or first line than the signed text has;
- a `follow` that says `Newer` or `Same` where the saved head is lost by believing it;
- an input that makes a call panic, or that costs far more than its size;
- a definition in a `specs/` folder that isn't what its standard says;
- a theorem that is stated so that it is empty, or proved from an axiom, or a build rule that turns proofs off without saying so;
- advice in the documents that loses or replaces a good saved head.

Not a vulnerability, since [the list of promises](docs/guarantees.md#what-we-do-not-promise) says it: a log that shows different heads to different people,
old heads, and entries about something else. A hole in Ed25519 belongs to [ratchet](https://github.com/BackendCat/ratchet), one in SHA-256 to
[passhash](https://github.com/BackendCat/passhash), and one in Rattle's compiler or in AnTT to [Rattle](https://github.com/anthropics/rattle).

## How to report

Use "Report a vulnerability" on the Security tab of the repository, which is private. Please do not open a public issue before there is a
fix. Say the version, what you called, and what you saw.

Only the latest version is maintained.
