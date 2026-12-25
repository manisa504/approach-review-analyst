// The registry, the storage, the logs and the identity of the page. No resource accepts a stored key.
param location string
param reviewerId string

var suffix = uniqueString(resourceGroup().id)
var role = {
  pullImage: '7f951dda-4ed3-4680-a7ca-43fe172d538d'
  writeBlobs: 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
  readBlobs: '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
  sendTelemetry: '3913510d-42f4-4e42-8a64-420c390055eb'
}
func roleId(id string) string => subscriptionResourceId('Microsoft.Authorization/roleDefinitions', id)

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'approach-review-page'
  location: location
}

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: 'approachreview${suffix}'
  location: location
  sku: { name: 'Basic' }
  properties: { adminUserEnabled: false }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'review${suffix}'
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
  resource blobs 'blobServices' = {
    name: 'default'
    resource reviews 'containers' = { name: 'reviews' }
  }
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'approach-review-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
    workspaceCapping: { dailyQuotaGb: json('0.1') }
  }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'approach-review-insights'
  location: location
  kind: 'web'
  properties: { Application_Type: 'web', WorkspaceResourceId: logs.id, DisableLocalAuth: true }
}

resource pullImage 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, identity.id, role.pullImage)
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roleId(role.pullImage)
  }
}

resource writeBlobs 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage::blobs::reviews
  name: guid(storage.id, identity.id, role.writeBlobs)
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roleId(role.writeBlobs)
  }
}

// The reviewer can read the stored decisions, which the live checks need.
resource readBlobs 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage::blobs::reviews
  name: guid(storage.id, reviewerId, role.readBlobs)
  properties: { principalId: reviewerId, principalType: 'User', roleDefinitionId: roleId(role.readBlobs) }
}

resource sendTelemetry 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: insights
  name: guid(insights.id, identity.id, role.sendTelemetry)
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roleId(role.sendTelemetry)
  }
}

output all object = {
  identityId: identity.id
  clientId: identity.properties.clientId
  registry: registry.properties.loginServer
  storageUrl: storage.properties.primaryEndpoints.blob
  logsId: logs.id
  telemetry: insights.properties.ConnectionString
}
