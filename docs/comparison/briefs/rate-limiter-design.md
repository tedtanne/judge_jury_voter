Write a one-page design document for a per-tenant rate limiter in our API gateway.

Context: the gateway is a stateless Go service behind a load balancer, 12 instances, about 40,000 requests per second at peak. Tenants are identified by an API key. Today there is no limit, and one tenant's batch job slowed everyone down twice last month.

Requirements:
- Each tenant gets a limit in requests per minute, set per plan (free 600, pro 6,000, enterprise negotiated), changeable without a deploy.
- Over the limit, return 429 with a Retry-After header.
- Limits must hold across all gateway instances, not per instance.
- The limiter must not add more than 2 ms at p99.
- If the shared store is unavailable, say what the gateway does and why.
- Operators need to see who is being limited and by how much.

The document must cover: the algorithm and why it was chosen over the alternatives, where state lives, failure behaviour, how limits are configured and changed, observability, a rollout plan with a kill switch, and the open questions you would want answered before building. Keep it to about 600 words.
