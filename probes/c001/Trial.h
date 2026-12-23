// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef TRIAL_H
#define TRIAL_H
STATIC EFI_GUID mTrialGuid = {0xe01b0eaa,0x20a1,0x4cb7,{0x8c,0x01,0xe5,0x31,0xa1,0x28,0xb5,0x00}};
typedef struct {
  EFI_HANDLE Parent;
  VOID *Buffer;
  UINTN Length;
  UINT32 Crc;
  UINT32 ConfigCount;
  UINT32 ConfigLength;
} TRIAL;
#endif
