# Incident response: attendance devices and forged punches

For HR Managers and the system administrator. Use this when punches look forged, a device may be
compromised or stolen, or someone may have pushed data to `/iclock/` that did not come from your
devices.

## 1. Stop new punches (minutes)

1. **Biometric Device → (the device) → untick Enabled → Save.** The device's requests are then
   ignored (it still gets a plain `OK`), and its stored punches are no longer turned into check-ins.
   Do this for every device you are unsure about.
2. **Biometric Settings → Push Device Security → tick "Only Accept Push Devices From Allowed IP
   Addresses"** and list only your offices' public IP addresses. Pushes from anywhere else are dropped.
3. If a device was stolen or its serial number leaked: delete the Biometric Device record (or change
   its Serial Number (SN)). The serial number cannot be rotated on the device itself.
4. If the Comm Key of a Pull device may be known: change it on the device (Menu › Comm. ›
   Connection) and in **Biometric Device → Comm Key / Password**.

## 2. Freeze payroll (same day)

Do not submit a Payroll Entry or Salary Slips for the affected period until step 4 is done. Put any
draft Payroll Entry on hold and tell Accounts.

## 3. Find what was affected

- **Biometric Attendance Log** (button **Punch Logs** on the device): filter by Device and Timestamp.
  Look for punches at odd hours, many PINs in a short time, or old (back-dated) timestamps.
  Raw punches are kept here even after processing. Do not delete them; they are the evidence.
- **Employee Checkin**: filter by Device ID (the device's location or name) and time.
- **Biometric Device → Last Seen From IP / Last Sync Status / Device Info**: the address and data of the last
  contact.
- **Error Log**: entries titled "ZKTeco push request failed" or "ZKTeco push: too many punches in
  one request".
- The web server access log (`/iclock/` requests and their source IPs), from the system administrator.

## 4. Correct the records

1. Cancel and delete the forged **Employee Checkin** records.
2. Cancel the **Attendance** of the affected days. HR Handbook penalties, half-day deductions and
   overtime records created from it must be cancelled too.
3. Re-enable the device only after step 1 is in place, then use **Actions → Full Sync Now** (Pull) or
   **Re-upload All Logs From Device** (Push) to fetch the genuine punches again. Punches already
   imported are skipped. Use **Retry Unprocessed Punches** for punches that failed.
4. Let the daily job re-mark attendance (or mark it with the HRMS attendance tools), check the
   affected employees' dashboards, then release payroll.

## 5. Afterwards

- Record what happened, the period affected, and the employees involved.
- Check who has the HR Manager / System Manager roles and remove anyone who should not.
- Keep the IP allowlist on.
