# AWS Budget setup (S1)

Create this **before the first deploy**. Not yet created. Requires working AWS credentials for the target account.

**To confirm before running:**
- The four alert thresholds. The scoring sheet says "USD 10 with the 4 alerts" without listing them. The set below (50%, 80%, 100% actual, 100% forecasted) is my assumption. Check the course's common requirements or `GRADING.md` and change it if it differs.
- The account id, and the e-mail address that receives alerts.

`budget.json`
```json
{
  "BudgetName": "p05-docs-mcp-service",
  "BudgetLimit": { "Amount": "10", "Unit": "USD" },
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}
```

`notifications.json` (replace the address)
```json
[
  {"Notification": {"NotificationType": "ACTUAL",     "ComparisonOperator": "GREATER_THAN", "Threshold": 50,  "ThresholdType": "PERCENTAGE"},
   "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your-email>"}]},
  {"Notification": {"NotificationType": "ACTUAL",     "ComparisonOperator": "GREATER_THAN", "Threshold": 80,  "ThresholdType": "PERCENTAGE"},
   "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your-email>"}]},
  {"Notification": {"NotificationType": "ACTUAL",     "ComparisonOperator": "GREATER_THAN", "Threshold": 100, "ThresholdType": "PERCENTAGE"},
   "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your-email>"}]},
  {"Notification": {"NotificationType": "FORECASTED", "ComparisonOperator": "GREATER_THAN", "Threshold": 100, "ThresholdType": "PERCENTAGE"},
   "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your-email>"}]}
]
```

Command:
```
aws budgets create-budget --account-id <account-id> --profile <profile> \
  --budget file://budget.json --notifications-with-subscribers file://notifications.json
```
Verify with `aws budgets describe-budget --account-id <account-id> --budget-name p05-docs-mcp-service` and `aws budgets describe-notifications-for-budget ...`, and keep the output as budget proof.

Note: this budget covers the whole account. The cost estimate refers to the tag `course-project=P05` for the after-run comparison; that tag must be activated as a cost allocation tag in Billing before it appears in Cost Explorer.
