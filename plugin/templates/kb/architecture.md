---
status: draft         # draft | approved
verified_at: ""
commit: ""
---
# <System or area> architecture

<!-- ask: In two or three sentences, what does this system do and for whom? | look: README, landing page, main entry points -->
**Overview**:

<!-- ask: Which parts (services, apps, workers, databases, queues) make up the system, and what does each own? | look: repo list in .devrail/project.json, docker-compose, deployment files -->
**Components**:

| Component | Repository or folder | Owns | Talks to |
|---|---|---|---|

<!-- ask: How does a typical request or job flow through the components, end to end? | look: routes, controllers, queue consumers, HTTP clients -->
**Main flows**:

<!-- ask: Where and how is it deployed (environments, hosting, CI/CD)? | look: CI files, Dockerfiles, infrastructure folders -->
**Deployment**:

<!-- ask: Which external services does it depend on (payments, email, auth, storage)? | look: config files, .env.example, SDK dependencies -->
**External dependencies**:

<!-- ask: What are the known weak spots, limits or planned changes? -->
**Known limits and open questions**:
