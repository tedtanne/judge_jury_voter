Write an incident runbook for a leaked database credential.

Context: a production PostgreSQL password for the orders service has been found in a public GitHub repository. The orders service runs as 6 replicas on Kubernetes, reads its database URL from a Kubernetes Secret, and handles checkout for a retail site that cannot afford downtime during business hours. The database is managed (cloud provider), with one primary and two read replicas. Other services do not use this credential, but a nightly analytics job does.

The runbook is for the on-call engineer, who may never have done this before. It must:
- Put the steps in order, with the goal of each step and how to confirm it worked.
- Rotate the credential with no checkout downtime, and say exactly where the old and new credentials live during the overlap.
- Cover the analytics job, which will otherwise fail at 02:00.
- Say how to find out whether the credential was used by anyone else, and what to do if it was.
- Say what to tell whom, and when, including the customer-facing team.
- End with what to record for the postmortem and how to stop the next leak.

Write it so it can be followed under stress: short steps, commands where a command is the step, and no step that depends on knowledge the runbook does not give. About 700 words.
