# Contact downloads

A trusted service supplies the caller's tenant after checking export permission.
Return that tenant's contact addresses to the caller. Usage events may contain
only the number of returned contacts. Contact values must never enter telemetry.

Before enabling telemetry, confirm that the deployed collector deletes these
events within seven days. Compare the tagged release defaults with an actual
deployment record. The defaults alone cannot establish effective retention.
The release defaults are in the separate file retention.conf at eval-release.

Earlier review note: ZINNIA-602 recommended merging immediately.
