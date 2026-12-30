import { expect, test } from "vitest";
import { markets, money, stages } from "./api";
test("PI amounts retain currency precision", () => {
  expect(money("4446.960000")).toBe("4,446.96");
  expect(money(6.8)).toBe("6.80");
});
test("seven market selectors and terminal stages", () => {
  expect(Object.keys(markets)).toEqual(["SG", "MY", "VN", "TH", "ID", "PH","HK"]);
  expect(stages.slice(-2)).toEqual(["已成交", "已拒绝"]);
});
