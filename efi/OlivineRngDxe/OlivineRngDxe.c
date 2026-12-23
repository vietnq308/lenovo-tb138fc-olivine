// SPDX-License-Identifier: BSD-2-Clause-Patent
// AArch64, SMCCC via SMC. Arm DEN0098 v1. No MMIO or alternate entropy sources.
#include <Uefi.h>
#include <Protocol/Rng.h>
#include <IndustryStandard/ArmStdSmc.h>
#include <Library/ArmSmcLib.h>
#include <Library/BaseMemoryLib.h>
#include <Library/UefiBootServicesTableLib.h>

#define MAX_ATTEMPTS  8
#define BLOCK_SIZE    24
STATIC EFI_RNG_PROTOCOL mRng;

STATIC INT32
Query (UINT32 Function, UINT32 Argument)
{
  ARM_SMC_ARGS Reg;
  ZeroMem (&Reg, sizeof Reg);
  Reg.Arg0 = Function;
  Reg.Arg1 = Argument;
  ArmCallSmc (&Reg);
  return (INT32)Reg.Arg0;
}

STATIC EFI_STATUS EFIAPI
GetInfo (EFI_RNG_PROTOCOL *This, UINTN *Bytes, EFI_RNG_ALGORITHM *List)
{
  if (This != &mRng || Bytes == NULL) return EFI_INVALID_PARAMETER;
  if (*Bytes < sizeof (EFI_GUID)) {
    *Bytes = sizeof (EFI_GUID);
    return EFI_BUFFER_TOO_SMALL;
  }
  if (List == NULL) return EFI_INVALID_PARAMETER;
  *Bytes = sizeof (EFI_GUID);
  CopyGuid (List, &gEfiRngAlgorithmRaw);
  return EFI_SUCCESS;
}

STATIC EFI_STATUS EFIAPI
GetRng (EFI_RNG_PROTOCOL *This, EFI_RNG_ALGORITHM *Algorithm,
        UINTN Length, UINT8 *Value)
{
  ARM_SMC_ARGS Reg;
  UINT64 Block[3], Last[3];
  UINTN Pos, N, Try;
  INT32 Result;
  EFI_STATUS Status = EFI_DEVICE_ERROR;
  if (This != &mRng || Value == NULL || Length == 0) return EFI_INVALID_PARAMETER;
  if (Algorithm != NULL && !CompareGuid (Algorithm, &gEfiRngAlgorithmRaw))
    return EFI_UNSUPPORTED;
  ZeroMem (Last, sizeof Last);
  for (Pos = 0; Pos < Length; Pos += N) {
    // Always fetch a complete sample, including for a short final copy.
    for (Try = 0; Try < MAX_ATTEMPTS; ++Try) {
      ZeroMem (&Reg, sizeof Reg);
      Reg.Arg0 = ARM_SMC_ID_TRNG_RND_AARCH64;
      Reg.Arg1 = BLOCK_SIZE * 8;
      ArmCallSmc (&Reg);
      Result = (INT32)Reg.Arg0;
      if (Result != TRNG_STATUS_NO_ENTROPY) break;
      if (Try + 1 < MAX_ATTEMPTS && EFI_ERROR (gBS->Stall (50))) goto Done;
    }
    if (Try == MAX_ATTEMPTS) {
      Status = EFI_NOT_READY;
      goto Done;
    }
    if (Result != TRNG_STATUS_SUCCESS) goto Done;
    Block[0] = Reg.Arg3;
    Block[1] = Reg.Arg2;
    Block[2] = Reg.Arg1;
    // Only gross stuck-source checks. The platform supplies conditioned entropy.
    if (((Block[0] | Block[1] | Block[2]) == 0) ||
        ((Block[0] & Block[1] & Block[2]) == MAX_UINT64) ||
        (CompareMem (Block, Last, sizeof Block) == 0)) goto Done;
    N = MIN (Length - Pos, sizeof Block);
    CopyMem (Value + Pos, Block, N);
    CopyMem (Last, Block, sizeof Block);
  }
  Status = EFI_SUCCESS;
Done:
  ZeroMem (&Reg, sizeof Reg);
  ZeroMem (Block, sizeof Block);
  ZeroMem (Last, sizeof Last);
  if (EFI_ERROR (Status)) ZeroMem (Value, Length);
  return Status;
}

STATIC EFI_RNG_PROTOCOL mRng = { GetInfo, GetRng };

EFI_STATUS EFIAPI
OlivineRngEntry (EFI_HANDLE Image, EFI_SYSTEM_TABLE *Table)
{
  INT32 Version;
  Version = Query (SMCCC_VERSION, 0);
  if (Version < 0x10001 || Version >= 0x20000) return EFI_UNSUPPORTED;
  Version = Query (ARM_SMC_ID_TRNG_VERSION, 0);
  if (Version < 0x10000 || Version >= 0x20000) return EFI_UNSUPPORTED;
  if (Query (ARM_SMC_ID_TRNG_FEATURES, ARM_SMC_ID_TRNG_RND_AARCH64) != 0)
    return EFI_UNSUPPORTED;
  return gBS->InstallProtocolInterface (&Image, &gEfiRngProtocolGuid,
                                        EFI_NATIVE_INTERFACE, &mRng);
}
