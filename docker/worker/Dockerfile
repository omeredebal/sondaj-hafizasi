FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src

COPY src/SondajHafizasi.Worker/SondajHafizasi.Worker.csproj src/SondajHafizasi.Worker/
RUN dotnet restore src/SondajHafizasi.Worker/SondajHafizasi.Worker.csproj

COPY src/SondajHafizasi.Worker/ src/SondajHafizasi.Worker/
RUN dotnet publish src/SondajHafizasi.Worker/SondajHafizasi.Worker.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app
COPY --from=build /app/publish .

ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "SondajHafizasi.Worker.dll"]
