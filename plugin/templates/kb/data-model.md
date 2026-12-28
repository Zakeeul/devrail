---
status: draft         # draft | approved
verified_at: ""
commit: ""
---
# <Entity or table>

<!-- ask: What does this entity represent in the business? -->
**Meaning**:

<!-- ask: Which database or store holds it, and which app owns its schema? | look: migrations, ORM models, schema files -->
**Store and schema owner**:

<!-- ask: Which fields matter, and what rules do they follow? | look: migrations, model casts and validation -->
**Key fields**:

| Field | Type | Meaning | Rules (nullable, unique, enum, range) |
|---|---|---|---|

<!-- ask: How does it relate to other entities? | look: foreign keys, ORM relations -->
**Relations**:

<!-- ask: Which modules or apps read it, and which write it? | look: code map references to the model or table -->
**Read by / written by**:

<!-- ask: How are schema changes made (where migrations live, who reviews)? -->
**How it changes**:

<!-- ask: Does it hold personal or sensitive data? How is it protected or retained? -->
**Sensitive data and retention**:
