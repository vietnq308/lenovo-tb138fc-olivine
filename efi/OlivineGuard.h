// SPDX-License-Identifier: BSD-2-Clause-Patent
// Must follow successful fdt_check_full(). Only validates incoming metadata.
// FD copying and initial stack placement occur earlier and require separate proof.
STATIC BOOLEAN
OlivineFits (CONST UINT8 *Memory, INT32 Length, UINT64 Start, UINT64 Size)
{
  INT32 I;
  UINT64 Base, Bytes;
  if ((Size == 0) || (Start > MAX_UINT64 - Size)) return FALSE;
  for (I = 0; I < Length; I += 16) {
    Base = Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(Memory + I)));
    Bytes = Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(Memory + I + 8)));
    if ((Bytes <= MAX_UINT64 - Base) && (Base <= Start) && (Base + Bytes >= Start + Size)) return TRUE;
  }
  return FALSE;
}

STATIC BOOLEAN
OlivineWorkAreaOverlap (UINT64 A, UINT64 Size)
{
  if ((Size == 0) || (A > MAX_UINT64 - Size)) return TRUE;
  return Overlaps (A, A + Size, 0x90500000ULL, 0x9BC00000ULL) ||
    Overlaps (A, A + Size, 0xA0800000ULL, 0xA0840000ULL) ||
    Overlaps (A, A + Size, 0xB0100000ULL, 0xBBB00000ULL) ||
    Overlaps (A, A + Size, 0xC0000000ULL, 0xCE700000ULL) ||
    Overlaps (A, A + Size, 0xD0000000ULL, 0xE8000000ULL);
}

STATIC BOOLEAN
OlivineCheck (CONST VOID *Fdt)
{
  INT32 Len, Node, Res, I;
  INTN Items, J;
  CONST UINT8 *P;
  UINT64 Address, Size;
  if (FdtPathOffset (Fdt, "/soc/spi@980000/goodix-berlin@0") < 0 ||
      FdtPathOffset (Fdt, "/soc/ufshc@1d84000") < 0 ||
      FdtPathOffset (Fdt, "/soc/i2c@990000/cs35l43@40") < 0) return FALSE;
  P = FdtGetProp (Fdt, 0, "qcom,msm-id", &Len);
  if (!P || Len < 8 || Fdt32ToCpu (ReadUnaligned32 ((CONST UINT32 *)P)) != 356) return FALSE;
  Node = FdtPathOffset (Fdt, "/memory");
  if (Node < 0) return FALSE;
  P = FdtGetProp (Fdt, Node, "reg", &Len);
  // This board profile only accepts the two A002 ranges observed on TB138FC.
  if (!P || Len != 32 ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)P)) != 0x80000000ULL ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + 8))) != 0x3BB00000ULL ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + 16))) != 0xC0000000ULL ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + 24))) != 0x1C0000000ULL ||
      !OlivineFits (P, Len, 0x90500000ULL, 0x0B700000ULL) ||
      !OlivineFits (P, Len, 0x9C000000ULL, 0x02300000ULL) ||
      !OlivineFits (P, Len, 0xA0800000ULL, 0x40000ULL) ||
      !OlivineFits (P, Len, 0xB0000000ULL, 0x0BB00000ULL) ||
      !OlivineFits (P, Len, 0xC0000000ULL, 0x0E700000ULL) ||
      !OlivineFits (P, Len, 0xD0000000ULL, 0x18000000ULL)) return FALSE;
  Node = FdtPathOffset (Fdt, "/reserved-memory/cont_splash_region@9c000000");
  if (Node < 0) return FALSE;
  P = FdtGetProp (Fdt, Node, "reg", &Len);
  if (!P || Len != 16 || Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)P)) != 0x9C000000ULL ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + 8))) != 0x02300000ULL) return FALSE;
  Node = FdtPathOffset (Fdt, "/reserved-memory/pstore_region@b0000000");
  if (Node < 0) return FALSE;
  P = FdtGetProp (Fdt, Node, "reg", &Len);
  if (!P || Len != 16 || Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)P)) != 0xB0000000ULL ||
      Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + 8))) != 0x100000ULL) return FALSE;
  Res = FdtPathOffset (Fdt, "/reserved-memory");
  if (Res < 0) return FALSE;
  for (Node = FdtFirstSubnode (Fdt, Res); Node >= 0; Node = FdtNextSubnode (Fdt, Node)) {
    P = FdtGetProp (Fdt, Node, "reg", &Len);
    if (!P && Len == -FDT_ERR_NOTFOUND) continue;
    if (!P || Len <= 0 || Len % 16) return FALSE;
    for (I = 0; I < Len; I += 16) {
      Address = Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + I)));
      Size = Fdt64ToCpu (ReadUnaligned64 ((CONST UINT64 *)(P + I + 8)));
      if (OlivineWorkAreaOverlap (Address, Size)) return FALSE;
    }
  }
  if (Node != -FDT_ERR_NOTFOUND) return FALSE;
  Items = FdtGetNumberOfReserveMapEntries (Fdt);
  if (Items < 0) return FALSE;
  for (J = 0; J < Items; ++J) {
    if (FdtGetReserveMapEntry (Fdt, J, &Address, &Size) != 0 ||
        OlivineWorkAreaOverlap (Address, Size)) return FALSE;
  }
  return TRUE;
}
