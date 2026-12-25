# Spike Implementation: Wake eng-pm when a Blocked issue receives a comment

## Overview
This spike implements an event-driven wake mechanism for OPE issues in `Blocked` stage. When a new comment is added to such an issue, the system will trigger eng-pm via sessions_send with only the issue identifier (no auto-unblock).
