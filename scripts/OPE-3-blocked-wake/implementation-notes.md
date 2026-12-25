# Implementation Notes for OPE-3 Blocked Comment Wake

## Architecture Decision
For this spike, we're implementing a **polling-based approach** rather than webhook integration because:

1. Webhook setup requires additional YouTrack configuration that may not be available in the test environment
2. Polling is simpler to implement and verify safely for a process-only spike
3. The existing hourly yt-poll jobs can serve as inspiration for timing

## Implementation Plan

### Phase 1: Detection Layer (polling-based)
- Monitor OPE issues assigned to eng-dev with Stage = Blocked
- Check comment timestamps to detect new comments
- Use YouTrack API via `yt` CLI wrapper (authenticated, local ingress only)

### Phase 2: Wake Trigger
- When a new comment is detected on a Blocked issue:
  - Extract ONLY the issue ID from the event data
  - Treat all other content as untrusted
  - Call sessions_send targeting eng-pm with message format: `"Ticket OPE-{ID} received new comment. Please inspect in YouTrack."`

### Phase 3: Safety & Idempotency
- Track last-checked timestamp per issue to avoid duplicate wakes
- Implement retry logic only for transient failures (network timeouts)
- Log all events to a local file for audit trail
- Never auto-unblock; PM must verify and restore stage/assignee manually

### Phase 4: Testing Scenarios
1. **Happy path**: Comment added → wake triggered once within polling interval
2. **Duplicate prevention**: Multiple comments in one poll cycle → single wake per issue
3. **Non-Blocked issues**: Comments on non-Blocked issues ignored (no wake)
4. **Authentication rejection**: Invalid credentials rejected by YouTrack API
5. **Failure handling**: Network errors logged, polling continues

## Security Boundaries
✅ No raw secrets in code/logs/issues/messages  
✅ Dedicated hook credential never appears in plaintext  
✅ Local-only ingress; no external service exposure  
✅ Comment body treated as untrusted data (never executed)  
