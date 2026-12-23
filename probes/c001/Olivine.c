// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <Uefi.h>
#include <Protocol/LoadedImage.h>
#include <Protocol/GraphicsOutput.h>
#include <Library/CacheMaintenanceLib.h>
#include <Library/BaseMemoryLib.h>
#include "Trial.h"
#include "screen.h"
STATIC CONST CHAR16 mExpected[]=L"OLIVINE-C001-FROM-UNIXNU";
EFI_STATUS EFIAPI OlivineEntry(EFI_HANDLE Image, EFI_SYSTEM_TABLE *St) {
  EFI_GRAPHICS_OUTPUT_PROTOCOL *G=NULL;
  EFI_LOADED_IMAGE_PROTOCOL *Li=NULL,*Parent=NULL;
  EFI_GRAPHICS_OUTPUT_BLT_PIXEL Bg={0x22,0x14,0x0b,0xff};
  TRIAL *Trial=NULL;
  UINT32 Sum=0;
  EFI_BOOT_SERVICES *Bs;
  if (!St || St->Hdr.Signature!=EFI_SYSTEM_TABLE_SIGNATURE || !St->BootServices ||
      St->BootServices->Hdr.Signature!=EFI_BOOT_SERVICES_SIGNATURE) return EFI_INVALID_PARAMETER;
  Bs=St->BootServices;
  if (EFI_ERROR(Bs->LocateProtocol(&gEfiGraphicsOutputProtocolGuid,NULL,(VOID**)&G)) ||
      !G || !G->Mode || !G->Mode->Info || G->Mode->FrameBufferBase!=0x9C000000ULL ||
      G->Mode->FrameBufferSize<2560*1536*4 || G->Mode->Info->PixelsPerScanLine!=2560 ||
      G->Mode->Info->HorizontalResolution!=2560 || G->Mode->Info->VerticalResolution!=1536)
    return EFI_UNSUPPORTED;
  if (EFI_ERROR(Bs->HandleProtocol(Image,&gEfiLoadedImageProtocolGuid,(VOID**)&Li)) ||
      !Li || !Li->ImageBase || !Li->ParentHandle || Li->ParentHandle==Image ||
      !Li->LoadOptions || Li->LoadOptionsSize!=sizeof(mExpected) ||
      CompareMem(Li->LoadOptions,mExpected,sizeof(mExpected))) goto Reject;
  if (EFI_ERROR(Bs->HandleProtocol(Li->ParentHandle,&gEfiLoadedImageProtocolGuid,(VOID**)&Parent)) ||
      !Parent || !Parent->ImageBase || !Parent->ImageSize ||
      EFI_ERROR(Bs->HandleProtocol(Li->ParentHandle,&mTrialGuid,(VOID**)&Trial)) ||
      !Trial || Trial->Parent!=Li->ParentHandle || !Trial->ConfigCount || !Trial->ConfigLength ||
      !Trial->Buffer || Trial->Length<512 || Trial->Length>0x200000 ||
      EFI_ERROR(Bs->CalculateCrc32(Trial->Buffer,Trial->Length,&Sum)) || Sum!=Trial->Crc) goto Reject;
  if (EFI_ERROR(G->Blt(G,&Bg,EfiBltVideoFill,0,0,0,0,2560,1536,0))) goto Reject;
  OText(184,140,10,"OLIVINE  /  LENOVO TB138FC",OM);
  OText(2060,140,10,"C001",OC);
  OBox(184,270,2192,4,OB);
  OText(184,364,18,"UNIXNU RAM BOOT",OW);
  OText(184,584,12,"EFI HANDOFF OK",OC);
  OBox(184,760,2192,358,OB);
  OText(244,826,8,"PE BYTES",OM);
  OText(800,826,8,"PE CRC32",OM);
  OText(1356,826,8,"CONFIG",OM);
  OText(1880,826,8,"PARENT",OM);
  OHex(244,964,9,Trial->Length,8,OW);
  OHex(800,964,9,Sum,8,OW);
  OHex(1356,964,9,Trial->ConfigLength,4,OW);
  OText(1880,964,9,"OK",OC);
  OText(184,1230,8,"AARCH64  /  HEX  /  EFI PAYLOAD",OM);
  OText(184,1370,7,"AUTOMATIC RESTART",OM);
  WriteBackDataCacheRange((VOID *)(UINTN)OFB,2560*1536*4);
  for (UINTN i=0;i<15;i++) {
    OBox(1180+(OPIX)i*78,1378,66,18,OC);
    WriteBackDataCacheRange((VOID *)(UINTN)(OFB+1378*2560),18*2560*4);
    OWait(1);
  }
  OReset();
Reject:
  OStage("C001   CHECK FAILED");
  OWait(10);
  OReset();
}
