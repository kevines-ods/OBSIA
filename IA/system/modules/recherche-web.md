---
schema: 1
kind: module
name: recherche-web
description: Recherche web par un méta-moteur auto-hébergé — SearXNG, sans compte ni traçage.
description_en: Web search through a self-hosted meta search engine — SearXNG, no account, no tracking.
essentiel: false
question: Veux-tu que les agents puissent chercher sur le web avec un moteur SearXNG (déjà installé ou à installer plus tard) ?
question_en: Do you want the agents to search the web with a SearXNG engine (already installed or to be installed later)?
requiert:
  - noyau
---

## Ce que ce module apporte

Le MCP `searxng`.

## Pourquoi aucune sonde

L'instance est presque toujours distante, et la sonder impliquerait un appel
réseau — ce que l'installeur ne fait jamais (§13). La question suffit : qui a
une instance le sait.

## Sans ce module

Le skill `recherche` continue de fonctionner : il dit *où* chercher, en
commençant par le coffre. Seul le dernier recours — le web général par un
méta-moteur — devient indisponible.
