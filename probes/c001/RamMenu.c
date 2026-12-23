// SPDX-License-Identifier: BSD-2-Clause-Patent
// Only the TOML file is exposed. No Block I/O, persistent variables or UFS driver.
#include <PiDxe.h>
#include <Guid/EventGroup.h>
#include <Guid/FileInfo.h>
#include <Protocol/Bds.h>
#include <Protocol/FirmwareVolume2.h>
#include <Protocol/SimpleFileSystem.h>
#include <Protocol/LoadedImage.h>
#include <Library/BaseLib.h>
#include <Library/BaseMemoryLib.h>
#include <Library/DevicePathLib.h>
#include <Library/MemoryAllocationLib.h>
#include <Library/UefiBootServicesTableLib.h>
#include <Library/PcdLib.h>
#include <Library/UefiLib.h>
#include "screen.h"
#include "Trial.h"
#include "TomlBytes.h"

STATIC EFI_HANDLE mDriver;
STATIC TRIAL mRecord;
STATIC CONST CHAR16 mPath[] = L"\\EFI\\UniXNU\\unixnu.toml";
STATIC CONST CHAR16 mName[] = L"unixnu.toml";
typedef struct { EFI_FILE_PROTOCOL Io; UINTN Offset; BOOLEAN Root; } ITEM;
STATIC EFI_STATUS MakeFile (BOOLEAN Root, EFI_FILE_PROTOCOL **Out);

STATIC EFI_STATUS EFIAPI OpenFile (EFI_FILE_PROTOCOL *Self, EFI_FILE_PROTOCOL **Out, CHAR16 *Name, UINT64 Mode, UINT64 Attr) {
  if (!Self || !Out || !Name) return EFI_INVALID_PARAMETER;
  if (Mode!=EFI_FILE_MODE_READ || Attr) return EFI_WRITE_PROTECTED;
  if (!((ITEM *)Self)->Root || StrCmp(Name,mPath)) return EFI_NOT_FOUND;
  return MakeFile(FALSE,Out);
}
STATIC EFI_STATUS EFIAPI CloseFile (EFI_FILE_PROTOCOL *Self) {
  FreePool(Self);
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI NoDelete (EFI_FILE_PROTOCOL *Self) {
  CloseFile(Self);
  return EFI_WARN_DELETE_FAILURE;
}
STATIC EFI_STATUS EFIAPI ReadFile (EFI_FILE_PROTOCOL *Self, UINTN *Size, VOID *Buffer) {
  ITEM *F=(ITEM *)Self;
  if (!Size || (!Buffer && *Size)) return EFI_INVALID_PARAMETER;
  if (F->Root) { *Size=0; return EFI_SUCCESS; }
  if (F->Offset>sizeof(mConfig)) return EFI_DEVICE_ERROR;
  if (*Size>sizeof(mConfig)-F->Offset) *Size=sizeof(mConfig)-F->Offset;
  if (*Size) {
    CopyMem(Buffer,mConfig+F->Offset,*Size);
    F->Offset+=*Size;
    if (F->Offset==sizeof(mConfig)) mRecord.ConfigCount++;
  }
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI NoWrite (EFI_FILE_PROTOCOL *Self, UINTN *Size, VOID *Buffer) {
  return EFI_WRITE_PROTECTED;
}
STATIC EFI_STATUS EFIAPI GetPosition (EFI_FILE_PROTOCOL *Self, UINT64 *Position) {
  if (!Position) return EFI_INVALID_PARAMETER;
  *Position=((ITEM *)Self)->Offset;
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI SetPosition (EFI_FILE_PROTOCOL *Self, UINT64 Position) {
  ITEM *F=(ITEM *)Self;
  if (Position==MAX_UINT64) Position=sizeof(mConfig);
  if ((F->Root && Position) || Position>sizeof(mConfig)) return EFI_UNSUPPORTED;
  F->Offset=(UINTN)Position;
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI Info (EFI_FILE_PROTOCOL *Self, EFI_GUID *Type, UINTN *Size, VOID *Buffer) {
  UINTN Need=SIZE_OF_EFI_FILE_INFO+sizeof(mName);
  EFI_FILE_INFO *Fi=Buffer;
  if (!Type || !Size) return EFI_INVALID_PARAMETER;
  if (!CompareGuid(Type,&gEfiFileInfoGuid)) return EFI_UNSUPPORTED;
  if (*Size<Need) { *Size=Need; return EFI_BUFFER_TOO_SMALL; }
  if (!Fi) return EFI_INVALID_PARAMETER;
  ZeroMem(Fi,Need);
  *Size=Fi->Size=Need;
  Fi->Attribute=EFI_FILE_READ_ONLY;
  if (((ITEM *)Self)->Root) Fi->Attribute|=EFI_FILE_DIRECTORY;
  else {
    Fi->PhysicalSize=Fi->FileSize=sizeof(mConfig);
    CopyMem(Fi->FileName,mName,sizeof(mName));
  }
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI NoInfo(EFI_FILE_PROTOCOL *Self,EFI_GUID *Type,UINTN Size,VOID *Buffer) {
  return EFI_WRITE_PROTECTED;
}
STATIC EFI_STATUS EFIAPI NoFlush(EFI_FILE_PROTOCOL *Self) {return EFI_WRITE_PROTECTED;}
STATIC EFI_STATUS MakeFile (BOOLEAN Root, EFI_FILE_PROTOCOL **Out) {
  ITEM *F;
  if (!Out) return EFI_INVALID_PARAMETER;
  F=AllocateZeroPool(sizeof(*F));
  if (!F) return EFI_OUT_OF_RESOURCES;
  F->Root=Root;
  F->Io.Revision=EFI_FILE_PROTOCOL_REVISION;
  F->Io.Open=OpenFile; F->Io.Close=CloseFile; F->Io.Delete=NoDelete;
  F->Io.Read=ReadFile; F->Io.Write=NoWrite;
  F->Io.GetPosition=GetPosition; F->Io.SetPosition=SetPosition;
  F->Io.GetInfo=Info; F->Io.SetInfo=NoInfo; F->Io.Flush=NoFlush;
  *Out=&F->Io;
  return EFI_SUCCESS;
}
STATIC EFI_STATUS EFIAPI OpenVolume (EFI_SIMPLE_FILE_SYSTEM_PROTOCOL *Self,EFI_FILE_PROTOCOL **Out) {
  return MakeFile(TRUE,Out);
}
STATIC EFI_SIMPLE_FILE_SYSTEM_PROTOCOL mVolume={EFI_SIMPLE_FILE_SYSTEM_PROTOCOL_REVISION,OpenVolume};

// Obtain the exact unrelocated EFI application from the decompressed FV.
// Memory stays allocated until PSCI reset, including during child execution.
STATIC EFI_STATUS RunUni (VOID) {
  EFI_HANDLE *Handles=NULL,Fs=NULL;
  EFI_GUID *File=(EFI_GUID *)PcdGetPtr(PcdUniXNUApplicationFile);
  EFI_STATUS Status;
  UINTN Count=0;
  UINT32 Auth=0;
  EFI_FIRMWARE_VOLUME2_PROTOCOL *Fv;
  EFI_DEVICE_PATH_PROTOCOL *Path=NULL;
  MEDIA_FW_VOL_FILEPATH_DEVICE_PATH Node;
  Status=gBS->LocateHandleBuffer(ByProtocol,&gEfiFirmwareVolume2ProtocolGuid,NULL,&Count,&Handles);
  if (EFI_ERROR(Status)) return Status;
  EfiInitializeFwVolDevicepathNode(&Node,File);
  for (UINTN I=0; I<Count; I++) {
    if (EFI_ERROR(gBS->HandleProtocol(Handles[I],&gEfiFirmwareVolume2ProtocolGuid,(VOID **)&Fv))) continue;
    if (!DevicePathFromHandle(Handles[I])) continue;
    VOID *Buffer=NULL;
    UINTN Len=0;
    Status=Fv->ReadSection(Fv,File,EFI_SECTION_PE32,0,&Buffer,&Len,&Auth);
    if (Status!=EFI_SUCCESS || !Buffer) continue;
    mRecord.Buffer=Buffer;
    mRecord.Length=Len;
    Path=AppendDevicePathNode(DevicePathFromHandle(Handles[I]),(EFI_DEVICE_PATH_PROTOCOL *)&Node);
    break;
  }
  FreePool(Handles);
  if (!Path || !mRecord.Buffer || mRecord.Length<512 || mRecord.Length>0x200000) return EFI_NOT_FOUND;
  Status=gBS->CalculateCrc32(mRecord.Buffer,mRecord.Length,&mRecord.Crc);
  if (EFI_ERROR(Status)) return Status;
  mRecord.ConfigLength=sizeof(mConfig);
  Status=gBS->InstallProtocolInterface(&Fs,&gEfiSimpleFileSystemProtocolGuid,EFI_NATIVE_INTERFACE,&mVolume);
  if (EFI_ERROR(Status)) return Status;
  OStage("04   UNIXNU RAM LOAD");
  Status=gBS->LoadImage(FALSE,mDriver,Path,mRecord.Buffer,mRecord.Length,&mRecord.Parent);
  FreePool(Path);
  if (EFI_ERROR(Status)) return Status;
  Status=gBS->InstallProtocolInterface(&mRecord.Parent,&mTrialGuid,EFI_NATIVE_INTERFACE,&mRecord);
  if (EFI_ERROR(Status)) return Status;
  OStage("05   UNIXNU START");
  return gBS->StartImage(mRecord.Parent,NULL,NULL);
}
STATIC VOID EFIAPI TimeLimit (EFI_EVENT Event,VOID *Context) {
  OStage("C001   TIMER RESET");
  OReset();
}
STATIC VOID EFIAPI EmptyNotify(EFI_EVENT Event,VOID *Context) {}
STATIC VOID EFIAPI BdsEntry(EFI_BDS_ARCH_PROTOCOL *This) {
  EFI_EVENT End,Limit;
  EFI_STATUS Status;
  OStage("03   EDK II BDS");
  if (!EFI_ERROR(gBS->CreateEventEx(EVT_NOTIFY_SIGNAL,TPL_CALLBACK,EmptyNotify,NULL,&gEfiEndOfDxeEventGroupGuid,&End))) {
    gBS->SignalEvent(End);
    gBS->CloseEvent(End);
  }
  Status=gBS->CreateEvent(EVT_TIMER|EVT_NOTIFY_SIGNAL,TPL_CALLBACK,TimeLimit,NULL,&Limit);
  if (!EFI_ERROR(Status)) Status=gBS->SetTimer(Limit,TimerRelative,350000000ULL);
  if (!EFI_ERROR(Status)) Status=RunUni();
  OStage("C001   BDS RETURN");
  OHex(480,904,5,Status,16,OC);
  OWait(8);
  OReset();
}
STATIC EFI_BDS_ARCH_PROTOCOL mBds={BdsEntry};
EFI_STATUS EFIAPI J716fIoConsoleBdsInitialize(EFI_HANDLE ImageHandle, EFI_SYSTEM_TABLE *SystemTable) {
  mDriver=ImageHandle;
  return gBS->InstallMultipleProtocolInterfaces(&ImageHandle,&gEfiBdsArchProtocolGuid,&mBds,NULL);
}
