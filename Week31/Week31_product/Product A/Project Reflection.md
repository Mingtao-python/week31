# Project Reflection

I kept the first version small so I could explain the whole request path: read a bounded body, validate it, accept a job, run one local analysis step, and let the client poll. I chose a keyword-frequency baseline because it gives repeatable output without a paid API. It is not a substitute for a language model, and the service says that in the response.

The largest tradeoff is the in-memory worker. It keeps setup simple, but restart loses the job and result. The filename also stays a label; that avoids path mistakes but means this version does not preserve an uploaded file. Before making a real product, I would ask what retention and privacy rules are needed, then add persistent job records and a durable queue in a later module. The HTTP tests passed locally, but I would still rerun them after a clean install before handover.
