// The budget alert for the whole subscription. Create it before any other resource.
// A budget only sends email. It does not stop spending.
targetScope = 'subscription'

@description('The address that receives the alerts. Pass it on the command line. Never commit it.')
param alertEmail string

@description('The monthly limit in the billing currency of the account.')
param amount int = 10

@description('The first day of the month in which the budget starts.')
param startDate string = '2026-12-01'

resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'approach-review-monthly'
  properties: {
    category: 'Cost'
    amount: amount
    timeGrain: 'Monthly'
    timePeriod: { startDate: startDate }
    notifications: {
      actual50: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 50
        thresholdType: 'Actual'
        contactEmails: [ alertEmail ]
      }
      actual100: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 100
        thresholdType: 'Actual'
        contactEmails: [ alertEmail ]
      }
      forecast100: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 100
        thresholdType: 'Forecasted'
        contactEmails: [ alertEmail ]
      }
    }
  }
}
