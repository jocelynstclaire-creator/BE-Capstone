Manual CRUD, Ownership, RBAC, and Pagination Verification

Date: December 20, 2026
Environment: Local Flask development server (http://localhost:5001), branch unit-2-rbac

Summary of Verified Flows


1. Owner Lifecycle (researcher: mad_hatter, user_id: 1)

• Create (POST /experiments): Authenticated as mad_hatter, created experiment id: 14 ("Full CRUD Walkthrough Run", backend: "ibmq_qasm_simulator", shots: 2048) and received 201 Created with user_id: 1 and UTC timestamps (created_at, updated_at).
• Read (GET /experiments/14): Retrieved experiment 14 with the same token and received 200 OK with matching persisted fields.
• Update (PATCH /experiments/14): Updated description ("Updated description after verification") and status ("completed"), receiving 200 OK with refreshed updated_at. Immediately followed with GET /experiments/14 (200 OK) to confirm the changes persisted in SQLite.
• Delete (DELETE /experiments/14): Deleted experiment 14 and received 204 No Content. Immediately followed with GET /experiments/14 and received 404 NOT_FOUND ({"code": "NOT_FOUND", "message": "Experiment not found."}), confirming removal and missing-resource error formatting.

2. Authentication vs. Cross-User Authorization (experiment_id: 3, owned by mad_hatter)

• Unauthenticated request (GET /experiments/3 without Authorization header): Rejected with 401 Unauthorized (authentication failure prior to ownership evaluation).
• Cross-user access (researcher: queen_of_hearts): Sent GET /experiments/3, PATCH /experiments/3, and DELETE /experiments/3 with a valid non-owner JWT. All three were blocked by _get_authorized_experiment with 404 NOT_FOUND (privacy-preserving authorization denial so other users' experiment IDs cannot be enumerated).

3. Role Enforcement & Admin Bypass

• Admin panel role gate (GET /admin/panel):
 • mad_hatter (role: "researcher") -> 403 Forbidden ({"code": "FORBIDDEN", "message": "Admin role is required to access this resource."}).
 • admin (role: "admin") -> 200 OK with admin-only JSON payload.
• Admin ownership bypass (GET /experiments/3): Authenticated as admin against mad_hatter's experiment 3 and received 200 OK, confirming admin override access.

4. Bounded Pagination (GET /experiments?page=1&per_page=2)

• Authenticated as mad_hatter, requested page 1 with per_page=2 and received 200 OK with 2 items (len(items) <= per_page) along with accurate pagination metadata (page, per_page, total, pages).