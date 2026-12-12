---
schema: 1
kind: module
name: conteneurs
description: Conteneurs et reverse proxy — état, journaux, volumes, réseaux, compose, labels de routage, certificats TLS.
description_en: Containers and reverse proxy — state, logs, volumes, networks, compose, routing labels, TLS certificates.
essentiel: false
question: Veux-tu que les agents sachent administrer des conteneurs Docker ?
question_en: Do you want the agents to be able to administer Docker containers?
sondes:
  - commande:docker
  - commande:podman
requiert:
  - noyau
  - linux-poste
---

## Ce que ce module apporte

`conteneurs-docker` et `traefik`. Ils se renvoient l'un à l'autre selon la
couche où se situe le symptôme : le conteneur est mort, ou il répond mais pas
par son nom de domaine. Le renvoi n'a de sens que si les deux sont là.

## Pourquoi il dépend de `linux-poste`

Un conteneur qui ne démarre pas se diagnostique souvent une couche plus bas :
disque plein, service `docker` arrêté, port déjà pris. `conteneurs-docker`
renvoie à `diagnostic-linux` pour ces cas.
