# 2048 ReplicaSet lab

Run these commands from `single-node/learning-rs-2048`. The upstream game is a separate, ignored Git checkout. On a fresh checkout of this lab, fetch it once.

```sh
git clone https://github.com/gabrielecirulli/2048.git 2048
git -C 2048 checkout --detach 478b6ec346e3787f589e4af751378d06ded4cbbc
```

Start the game and check its health.

```sh
docker compose up --build --wait
docker compose ps
```

Open [2048](http://127.0.0.1:8080/). To use another host port, run
`HOST_PORT=8081 docker compose up --wait`. Stop with `docker compose down`.

## Using the image in a ReplicaSet

The image is `learning-rs-2048:local`. Each Pod can listen on port 8080
because it has its own IP. The game saves progress in browser local storage,
so replicas need no shared volume. Use HTTP GET on `/` at port 8080 for
a readiness probe.

For kind, load the built image into your chosen cluster first with
`kind load docker-image learning-rs-2048:local --name <cluster-name>`.
Use `imagePullPolicy: IfNotPresent` with that local tag.
