## Verification matrix

| Change type | Required run |
|---|---|
| Business code | Test command for the affected modules |
| Interfaces and data contracts | Contract tests and affected-module tests |
| Documentation | `canonwrit verify` and this repository's format checks |
| Configuration and dependencies | Startup smoke test and affected-module tests |
| Comments only, generated artifacts, and configuration | `canonwrit verify`; state why a business RED cannot be produced |

Verification results must be attached to the completion statement, naming the commands actually run and their results; items not run must state the reason and must not be written as passed.
