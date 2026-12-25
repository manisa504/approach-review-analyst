// The review page and its sign in. The sign in stores no client secret.
extension microsoftGraphV1

param location string
param reviewerId string
param image string

@description('False keeps the page off the internet while Azure turns the sign in on.')
param open bool
param base object

var name = 'approach-review'
var host = '${name}.${environment.properties.defaultDomain}'

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'approach-review-environment'
  location: location
  properties: {
    appLogsConfiguration: { destination: 'azure-monitor' }
    workloadProfiles: [ { name: 'Consumption', workloadProfileType: 'Consumption' } ]
  }
}

resource sendLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: environment
  name: 'logs'
  properties: { workspaceId: base.logsId, logs: [ { categoryGroup: 'allLogs', enabled: true } ] }
}

resource registration 'Microsoft.Graph/applications@v1.0' = {
  uniqueName: 'approach-review-demo'
  displayName: 'Approach Review Analyst demo'
  signInAudience: 'AzureADMyOrg'
  web: {
    redirectUris: [ 'https://${host}/.auth/login/aad/callback' ]
    implicitGrantSettings: { enableIdTokenIssuance: true }
  }
}

// Only an assigned person can sign in.
resource principal 'Microsoft.Graph/servicePrincipals@v1.0' = {
  appId: registration.appId
  appRoleAssignmentRequired: true
}

resource assignment 'Microsoft.Graph/appRoleAssignedTo@v1.0' = {
  appRoleId: '00000000-0000-0000-0000-000000000000'
  principalId: reviewerId
  resourceId: principal.id
}

resource graph 'Microsoft.Graph/servicePrincipals@v1.0' existing = {
  appId: '00000003-0000-0000-c000-000000000000'
}

resource consent 'Microsoft.Graph/oauth2PermissionGrants@v1.0' = {
  clientId: principal.id
  consentType: 'AllPrincipals'
  resourceId: graph.id
  scope: 'openid profile email'
}

resource page 'Microsoft.App/containerApps@2024-03-01' = {
  name: name
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${base.identityId}': {} } }
  dependsOn: [ assignment, consent ]
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      ingress: { external: open, targetPort: 8080, allowInsecure: false }
      registries: [ { server: base.registry, identity: base.identityId } ]
    }
    template: {
      containers: [
        {
          name: 'page'
          image: '${base.registry}/${image}'
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'AZURE_CLIENT_ID', value: base.clientId }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: base.telemetry }
            { name: 'STORAGE_URL', value: base.storageUrl }
            { name: 'PUBLIC_HOST', value: host }
          ]
        }
      ]
      scale: { minReplicas: 0, maxReplicas: 1 }
    }
  }
}

resource signIn 'Microsoft.App/containerApps/authConfigs@2024-03-01' = {
  parent: page
  name: 'current'
  properties: {
    platform: { enabled: true }
    globalValidation: { unauthenticatedClientAction: 'RedirectToLoginPage', redirectToProvider: 'azureactivedirectory' }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          clientId: registration.appId
          openIdIssuer: '${az.environment().authentication.loginEndpoint}${tenant().tenantId}/v2.0'
        }
        validation: { allowedAudiences: [ registration.appId ] }
      }
    }
  }
}

output url string = 'https://${host}'
