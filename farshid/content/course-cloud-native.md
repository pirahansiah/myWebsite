---
layout: farshid_default
title: "Cloud-Native with Kubernetes"
permalink: /notes/courses/cloud-native/
description: "Docker and Kubernetes fundamentals for cloud-native infrastructure."
---

[Docker](https://en.wikipedia.org/wiki/Docker_%28software%29) and [Kubernetes](https://en.wikipedia.org/wiki/Kubernetes) fundamentals for [cloud-native](https://en.wikipedia.org/wiki/Cloud-native_computing) infrastructure.

# [Cloud-Native](https://www.cncf.io/) Infrastructure with [Kubernetes](https://kubernetes.io/)

## [Docker](https://www.docker.com/) Basics

```bash
docker run -ti ubuntu:latest bash
docker ps -format $FORMAT
docker ps -l
docker commit ID
docker tag imageID my-image
docker run --rm -ti ubuntu sleep 5
docker run -d -ti ubuntu bash    # detached
docker attach name               # Ctrl+P /Q to detach
docker logs container_name -p
docker images
```

#Docker #Kubernetes #CloudNative