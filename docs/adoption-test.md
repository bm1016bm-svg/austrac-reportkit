# Adoption test

This repository has no evidence of real-world adoption yet. The next milestone is not more rules; it is validating whether the integration removes work from a real reporting pipeline.

## Target user

An engineer or vendor team that generates AUSTRAC SMR XML and can use AUSTRAC's public schema package. The tool is not aimed at analysts manually entering reports in AUSTRAC Online.

## Five-interview test

Use synthetic or legally shareable data only. Ask each team to show its current generate → validate → correct → upload loop and answer:

1. Where is XSD validation performed today?
2. Which errors are discovered only at upload or during compliance review?
3. Can SARIF or JSON be consumed by the existing CI system?
4. Is a schema-version diff useful during the 2026 form transition?
5. Would the team run this on every generated file without moving data outside its environment?

## Continue / stop criteria

Continue only if at least one team agrees to run a time-boxed pilot on its existing pipeline and identifies an error class not already handled well. Stop or reposition if all teams already receive equivalent local validation and actionable diagnostics from their vendor or internal platform.

Do not claim time savings, error reduction or compliance improvement until a pilot produces reviewable measurements.
