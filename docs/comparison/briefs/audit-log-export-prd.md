Write a product requirements document for an audit log export feature in our B2B SaaS.

Context: we sell a project-management product to mid-size companies. Enterprise customers keep asking for their audit logs (who did what, when, from where) so they can feed their own security tools. Today an admin can see the last 90 days of events in a web page, one page at a time. Three deals worth about $400k a year are blocked on this. Our security reviewer has already said that exported logs must not include other customers' data under any circumstances, and that the export itself must be audited.

The PRD must cover:
- Who the users are and what they need to do with the logs, with the jobs stated concretely.
- What is in scope for the first release and what is deliberately not, with reasons.
- The export formats and delivery mechanisms, and why those.
- Retention and limits, and what happens at the limits.
- Security and privacy requirements, as testable statements.
- How we will know the feature worked, with the measures and their targets.
- Risks, dependencies, and the open questions for engineering.

Write for an engineering lead who will estimate it and a security reviewer who will sign off on it. About 800 words. Do not include a timeline.
