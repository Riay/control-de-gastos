import { describe, expect, it } from "vitest";

import { currentMonth, money, monthLabel, shiftMonth, shortDate, toNumber } from "./format";

describe("formato", () => {
  it("formatea pesos mexicanos con centavos", () => {
    expect(money("1214.28")).toBe("$1,214.28");
    expect(money(null)).toBe("$0.00");
  });

  it("no corre la fecha un día por zona horaria", () => {
    expect(shortDate("2026-12-06")).toBe("6 dic");
  });

  it("navega entre meses cruzando el año", () => {
    expect(shiftMonth("2026-12", 1)).toBe("2027-01");
    expect(shiftMonth("2027-01", -1)).toBe("2026-12");
    expect(currentMonth(new Date(2026, 11, 4))).toBe("2026-12");
  });

  it("etiqueta de mes en español", () => {
    expect(monthLabel("2026-12")).toBe("Diciembre de 2026");
  });

  it("convierte montos de la API", () => {
    expect(toNumber("272.11")).toBe(272.11);
    expect(toNumber("")).toBe(0);
  });
});
