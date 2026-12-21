FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src

COPY src/SondajHafizasi.Api/SondajHafizasi.Api.csproj src/SondajHafizasi.Api/
RUN dotnet restore src/SondajHafizasi.Api/SondajHafizasi.Api.csproj

COPY src/SondajHafizasi.Api/ src/SondajHafizasi.Api/
RUN dotnet publish src/SondajHafizasi.Api/SondajHafizasi.Api.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
COPY --from=build /app/publish .

ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "SondajHafizasi.Api.dll"]
