# Response contract

The bridge result must follow this contract exactly. A malformed response is dropped and NOT retried.

## Status values

`CONFIRMED`, `PARTIALLY_CONFIRMED`, `REQUESTED`, `EXCEPTION`, `VOIDED`, `CANCELLED`, `CANCEL_REQUESTED`.

## Required fields (all statuses)

- `status`: one of the values above
- `appt_req`: the original appointment request

## CONFIRMED / PARTIALLY_CONFIRMED

- `appt_conf_dttm` **OR** `appt_conf_time_range.start`: at least one must be present (confirmed time).
- `appt_conf_code` ← bridge `confirmation` (appt_conf_code is the warehouse confirmation / appointment number).
- `appt_conf_dttm` ← bridge `slot.appointmentTime`.
- `appt_conf_time_range` ← bridge `slot.appointmentConfirmRange` (start/end).
- `appt_sys_refs` ← bridge `appointmentSystemReferences`.

PARTIALLY_CONFIRMED: some POs booked, some rejected. Every requested PO appears once in `appt_sys_refs.ref_nums_status`. Each group has a status:

- CONFIRMED group: `{ "status": "CONFIRMED", "ref_nums": ["<original poNumber>", ...] }`
- EXCEPTION group: `{ "status": "EXCEPTION", "exc_type": "<ErrorType>", "exc_msg_det": "...", "exc_msg_sum": "...", "ref_nums": ["SO197553", ...] }`

Each PO's `ref_nums` value is the original `poNumber` string. Do not coerce with `Number()`. A null or missing PO is treated as confirmed.

## EXCEPTION

- `exc_type` ← bridge `error.code`: required, any non-empty value. Known types: `ORDER_NOT_FOUND`, `ORDER_CANCELLED`, `NO_SLOTS_FOUND`, `SLOTS_NOT_OPEN`, `RC_NOT_FOUND`, `REQ_OPT_NOT_FOUND`, `CUST_REVIEW_REQUIRED`, `REQUIRED_INFO_NOT_FOUND`, `CALL_NOT_ANSWERED`, `CAPTCHA_NOT_RESOLVED`, `NOT_SCHEDULABLE_WITH_SYSTEM`, `CONFIRMATION_MODIFICATION`, `UNHANDLED_ERROR`, `AUTHENTICATION_FAILED`, `GENERIC`.
- `exc_msg_sum` ← bridge `error.message` (short summary).
- `exc_msg_det` ← bridge `error.description` (detail message).
- `nearest_available_slots` ← bridge `error.nearestAvailableSlots` (list of ISO 8601 datetimes, NO_SLOTS_FOUND only).
- `max_availability_range_in_days` ← bridge `max_availability_range_in_days` (number, NO_SLOTS_FOUND only).
- `appt_open_date` ← bridge `error.apptOpenDate` (ISO 8601 datetime, SLOTS_NOT_OPEN only).
- `invalid_field` + `request_options_metadata` (REQ_OPT_NOT_FOUND): `invalid_field` is the **exact same Payload 2.0 field name** the bridge reads (e.g. `reasonCode`, not `reason`). `request_options_metadata` is keyed by that field with `req_option` (the value tried) and `available_options` (non-empty list).
- `review_field` + `request_options_metadata` (CUST_REVIEW_REQUIRED): same rule, using `review_field`.

AUTHENTICATION_FAILED: must include `authenticationLocked` (boolean), `userId`, and `userGroup` (cred_authentication_locked_by_req, cred_userId, cred_group). Locks the credential.

## Core mapping (awsUtils.ts formatResponse)

The bridge returns `AppointmentResult` shapes; the core formats them:

- `appt_conf_dttm` ← `slot.appointmentTime`
- `appt_conf_time_range` ← `slot.appointmentConfirmRange`
- `appt_conf_code` ← `confirmation`
- `appt_sys_refs` ← `appointmentSystemReferences`
- `exc_type` ← `error.code`
- `exc_msg_sum` ← `error.message`
- `exc_msg_det` ← `error.description`
- `nearest_available_slots` ← `error.nearestAvailableSlots`
- `invalid_field` ← `invalidField`
- `request_options_metadata` ← `requestOptionsMetadata` (passed verbatim, no transformation)

The bridge must build `requestOptionsMetadata` as `{ <invalid_field>: { available_options: [ ... ], req_option: "..." } }` with **snake_case** `available_options` key and a non-empty list.

## Source of truth

bridge-porting `response-format.md` and core `src/utils/awsUtils.ts` `formatResponse` (~L355-421) are the authoritative sources. This file is a summary. When they conflict, they win.
