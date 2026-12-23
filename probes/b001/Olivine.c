// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <Uefi.h>
#include <Protocol/LoadedImage.h>
#include <Protocol/GraphicsOutput.h>
#include <Library/CacheMaintenanceLib.h>
#include "screen.h"

EFI_STATUS EFIAPI OlivineEntry(EFI_HANDLE Image, EFI_SYSTEM_TABLE *St) {
  EFI_GRAPHICS_OUTPUT_PROTOCOL *G = NULL;
  EFI_LOADED_IMAGE_PROTOCOL *Li = NULL;
  EFI_MEMORY_DESCRIPTOR *Map = NULL;
  EFI_GRAPHICS_OUTPUT_BLT_PIXEL Bg = {0x22,0x14,0x0b,0xff};
  UINTN Bytes=0,Key=0,Step=0;
  UINT32 Ver=0,Sum=0;
  EFI_STATUS R;
  EFI_BOOT_SERVICES *Bs;
  if(!St || St->Hdr.Signature!=EFI_SYSTEM_TABLE_SIGNATURE || !St->BootServices ||
     St->BootServices->Hdr.Signature!=EFI_BOOT_SERVICES_SIGNATURE) return EFI_INVALID_PARAMETER;
  Bs=St->BootServices;
  OStage("05   EFI APPLICATION");
  if(EFI_ERROR(Bs->HandleProtocol(Image,&gEfiLoadedImageProtocolGuid,(VOID**)&Li)) || !Li || !Li->ImageBase) return EFI_LOAD_ERROR;
  if(EFI_ERROR(Bs->LocateProtocol(&gEfiGraphicsOutputProtocolGuid,NULL,(VOID**)&G)) ||
      !G || !G->Mode || !G->Mode->Info ||
      G->Mode->FrameBufferBase!=0x9C000000ULL || G->Mode->FrameBufferSize<2560*1536*4 ||
      G->Mode->Info->PixelsPerScanLine!=2560 || G->Mode->Info->HorizontalResolution!=2560 ||
      G->Mode->Info->VerticalResolution!=1536) return EFI_UNSUPPORTED;
  R=Bs->GetMemoryMap(&Bytes,NULL,&Key,&Step,&Ver);
  if(R!=EFI_BUFFER_TOO_SMALL || !Step || !Bytes || Bytes>0x100000 || Step>1024) return EFI_DEVICE_ERROR;
  Bytes+=16*Step;
  if(EFI_ERROR(Bs->AllocatePool(EfiLoaderData,Bytes,(VOID**)&Map))) return EFI_OUT_OF_RESOURCES;
  R=Bs->GetMemoryMap(&Bytes,Map,&Key,&Step,&Ver);
  if(EFI_ERROR(R) || Step<sizeof(*Map) || !Bytes || Bytes%Step) return EFI_LOAD_ERROR;
  if(EFI_ERROR(Bs->CalculateCrc32(Map,Bytes,&Sum)))return EFI_CRC_ERROR;
  Bs->FreePool(Map);
  if(EFI_ERROR(G->Blt(G,&Bg,EfiBltVideoFill,0,0,0,0,2560,1536,0)))return EFI_DEVICE_ERROR;
  OText(192,140,10,"OLIVINE  /  LENOVO TB138FC",OM);
  OText(1950,140,10,"B001",OC);
  OBox(192,270,2176,4,OB);
  OText(192,358,24,"UEFI BOOT SERVICES",OW);
  OText(192,608,11,"EFI APPLICATION STARTED",OC);
  OBox(192,788,2176,338,OB);
  OText(246,846,8,"UEFI REV",OM);
  OText(772,846,8,"MEMORY MAP",OM);
  OText(1372,846,8,"MAP CRC32",OM);
  OText(1940,846,8,"EFI GOP",OM);
  OHex(246,974,9,St->Hdr.Revision,8,OW);
  OHex(772,974,9,Bytes/Step,4,OW);
  OText(1020,974,9,"HEX",OM);
  OHex(1372,974,9,Sum,8,OW);
  OText(1940,974,9,"OK",OC);
  OText(192,1260,9,"EDK II   /   AARCH64   /   2560 X 1536",OW);
  OText(192,1380,7,"AUTOMATIC RESTART",OM);
  WriteBackDataCacheRange((VOID *)(UINTN)OFB,2560*1536*4);
  for(UINTN i=0;i<16;i++) {
    OBox(1180+(OPIX)i*74,1390,64,18,OC);
    WriteBackDataCacheRange((VOID *)(UINTN)(OFB+1390*2560),18*2560*4);
    OWait(1);
  }
  OReset();
}
