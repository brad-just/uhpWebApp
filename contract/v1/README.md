# API contract fixtures (v1)

Example response bodies for `/api/v1`, shared by `uhpWebApp` and `uhpProject` (the mobile app).
Each repository keeps its **own identical copy** and tests against it, so neither needs the other
to run its tests:

- the web app checks that its real responses have exactly these shapes (`tests/test_mobile_api.py`);
- the mobile app feeds these bodies through its real HTTP client with `fetch` mocked
  (`__tests__/contract.test.ts`).

Change the contract by editing the fixtures **in both repositories in the same change** (and bump
nothing else: the path carries the version). A list in a fixture shows the *variants* an item can take: that is how a nullable field is written
(one item with a value, one with `null`). A `null` therefore means "null in this variant".
