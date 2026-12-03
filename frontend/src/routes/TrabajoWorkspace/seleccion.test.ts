import { describe, expect, it } from "vitest";
import { tildar } from "./seleccion";

const IDS = [10, 11, 12, 13, 14];
const lista = (s: Set<number>) => [...s].sort();

describe("tildar piezas, con shift para un rango (A31)", () => {
  it("tilda hacia abajo todo lo que va del ancla a la pieza", () => {
    expect(lista(tildar(new Set([11]), IDS, 11, 13, true, true))).toEqual([11, 12, 13]);
  });

  it("tilda hacia arriba igual", () => {
    expect(lista(tildar(new Set([13]), IDS, 13, 11, true, true))).toEqual([11, 12, 13]);
  });

  it("destilda un rango entero", () => {
    expect(lista(tildar(new Set(IDS), IDS, 11, 13, false, true))).toEqual([10, 14]);
  });

  it("con shift y sin ancla tilda una sola", () => {
    expect(lista(tildar(new Set(), IDS, null, 12, true, true))).toEqual([12]);
  });

  it("sin shift no toca a las del medio, ni el conjunto que le pasan", () => {
    const antes = new Set([10]);
    expect(lista(tildar(antes, IDS, 10, 13, true, false))).toEqual([10, 13]);
    expect(lista(antes)).toEqual([10]);
  });
});
