# WILE-E docker

## To start and enter docker: 
cd wilee_docker  
docker compose up -d  
docker exec -it ros2_jammy bash  

## After changing Dockerfile:
docker build -t ros2_jammy .  

## After changing docker-compose.yml and/or above image:
docker compose build  
