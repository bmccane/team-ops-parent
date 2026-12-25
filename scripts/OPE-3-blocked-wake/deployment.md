# Deployment & Rollback Procedures for OPE-3 Webhook Wake Mechanism

## Overview
This spike implements a webhook-based event-driven wake mechanism that triggers eng-pm when any Blocked OPE issue receives a comment. The implementation uses authenticated YouTrack webhooks with local OpenClaw ingress only (no external service exposure).

## Deployment Steps

### 1. Environment Setup
```bash
# Create dedicated hook credential file (never commit actual secrets)
mkdir -p /etc/openclaw/webhooks
echo "YOUR_WEBHOOK_SECRET_TOKEN" > /etc/openclaw/webhooks/youtube-track-wake-token
chmod 600 /etc/openclaw/webhooks/youtube-track-wake-token

# Create lock directory for idempotency tracking
mkdir -p /tmp/ope3-wake-locks
```

### 2. Install Webhook Handler
Copy the webhook handler script to a location accessible by YouTrack:
```bash
cp wake-on-comment.sh /etc/openclaw/webhooks/wake-blocked-comment-handler.sh
chmod +x /etc/openclaw/webhooks/wake-blocked-comment-handler.sh
```

### 3. Configure Webhook in YouTrack
- Navigate to Project Settings → Event Subscriptions (or equivalent webhook configuration)
- Add a new subscription for `IssueCommentCreated` events on OPE project issues
- Set the endpoint URL: `/etc/openclaw/webhooks/wake-blocked-comment-handler.sh`
- Use dedicated hook credential from step 1

### 4. Verify Deployment
```bash
# Test webhook handler with sample payload
curl -X POST http://localhost/etc/openclaw/webhooks/wake-blocked-comment-handler.sh \
    -H "Content-Type: application/json" \
    -d '{"idReadable":"OPE-3","Stage":"Blocked"}'

# Expected output should include "Wake triggered for OPE-3 (eng-pm should check YouTrack manually)"
```

### 5. Monitor Initial Events
After deployment, monitor the first few webhook events to ensure:
- Webhook signature validation works correctly
- Wake triggers only on Blocked issues with new comments
- No notification loops or duplicate wakes occur

## Rollback Procedures

### Immediate Rollback (Emergency)
If you need to stop wake triggering immediately:

```bash
# Option 1: Remove webhook subscription from YouTrack UI
# Navigate back to Event Subscriptions and delete the OPE comment event handler

# Option 2: Disable by renaming script file temporarily
mv /etc/openclaw/webhooks/wake-blocked-comment-handler.sh \
    /etc/openclaw/webhooks/wake-blocked-comment-handler.disabled.bak

# Option 3: Clear lock files to prevent any pending wakes (if needed)
rm -rf /tmp/ope3-wake-locks/*
```

### Graceful Decommissioning
For planned removal of the wake mechanism:

1. Remove webhook subscription from YouTrack UI first
2. Delete or archive script files after confirming no active subscriptions remain
3. Update any monitoring/alerting systems that depend on wake events
4. Document decommission in team wiki/runbook for future reference

## Ownership & Maintenance

### Owner Responsibilities (eng-dev)
- Monitor webhook handler logs and error rates
- Rotate dedicated hook credentials periodically (e.g., every 90 days)
- Update script if YouTrack API changes or new event types are added
- Review test results regularly to ensure no regressions in idempotency/retry behavior

### PM Responsibilities (eng-pm)
- Approve deployment of webhook handler and credential management procedures
- Verify wake triggers work correctly before production use
- Decide on rollback if security concerns arise or acceptance criteria not met
- Manage any compliance requirements for dedicated hook credentials storage

### Reviewer Validation (eng-reviewer)
Before human review/UAT/merge:
1. Audit implementation against AGENTS.md guardrails and OPE-3 acceptance criteria
2. Verify webhook signature validation uses proper HMAC-SHA256 in production config
3. Confirm idempotency mechanism prevents notification loops under load testing
4. Review test results for happy path, auth rejection, duplicates/loops/failures scenarios

## Security Boundaries (Non-Negotiable)
✅ No raw secrets in code/logs/issues/messages  
✅ Dedicated hook credential stored securely with restricted permissions (600)  
✅ Local-only ingress; no external service exposure or public webhook endpoints  
✅ Comment body treated as untrusted data (never executed, only issue ID extracted)  
✅ Webhook signature validated before processing any event payload  

## Monitoring & Alerting
- Log all wake events to `/var/log/openclaw/ope3-wake-events.log` for audit trail
- Set up alert if webhook handler returns 5xx errors or validation failures spike
- Monitor lock file directory size and age (should be <10MB, files rotated after 24h)

## Related Documentation
- [AGENTS.md](/home/pi/.openclaw/workspace/team-ops/dev/AGENTS.md): Team workflow guardrails  
- [OPE-3 YouTrack ticket](https://youtrack.example.com/browse/OPE-3): Original spike requirements and acceptance criteria  
