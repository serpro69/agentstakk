# Banner

> Status: in-progress

## Task 1. Configure banner.conf

- **Status:** done
- **Docs:** [Setting](implementation.md#setting)
- [x] Add the default setting.

## Task 2. Read the setting in show.sh

- **Status:** done
- **Depends on:** Task 1
- **Docs:** [Display](implementation.md#display)
- [x] Print the configured message.

## Task 3. Final verification

- **Kind:** final-verification
- **Status:** pending
- **Depends on:** Task 1, Task 2
- [ ] Run `/kk:test` on both messages.
- [ ] Run `/kk:document` for operator guidance.
- [ ] Run `/kk:review-code` for shell quality.
- [ ] Run `/kk:review-behavior` for configured output.
- [ ] Run `/kk:review-security` for configuration trust.
- [ ] Run `/kk:review-spec` for the complete implementation.
- [ ] Record the default output in the verification notes.
