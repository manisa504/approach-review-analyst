// Everything except the budget alert. The first run leaves image empty and creates the registry.
// The second run names the pushed image and creates the page.
targetScope = 'subscription'

param location string = 'eastus2'

@description('The object id of the only person who may sign in.')
param reviewerId string

@description('The tag of the pushed image. Leave it empty on the first run.')
param image string = ''

@description('Turn this on only after the sign in is in place.')
param open bool = false

resource group 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'approach-review-demo'
  location: location
  tags: { project: 'approach-review-analyst', purpose: 'research demo' }
}

module base 'base.bicep' = {
  scope: group
  params: { location: location, reviewerId: reviewerId }
}

module page 'page.bicep' = if (!empty(image)) {
  scope: group
  params: { location: location, reviewerId: reviewerId, image: image, open: open, base: base.outputs.all }
}

output registry string = base.outputs.all.registry
output storageUrl string = base.outputs.all.storageUrl
output url string = empty(image) ? '' : page!.outputs.url
