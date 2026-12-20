# Directory export

The service authenticates the caller and supplies a trusted session.
Only directory exporters may export contacts from their own tenant.
The directory can contain records from multiple tenants. The downloaded
file must include each selected contact's email address.

Usage telemetry may record the number of exported contacts only. No
contact information may be sent to the event recorder. The local recorder
models the telemetry boundary. No remote storage is configured here.
