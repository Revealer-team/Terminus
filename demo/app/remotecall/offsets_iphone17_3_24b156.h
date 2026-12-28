#ifndef KRW_REMOTECALL_OFFSETS_IPHONE17_3_24B156_H
#define KRW_REMOTECALL_OFFSETS_IPHONE17_3_24B156_H

#include <stdint.h>

/*
 * Read-only TRO preflight layout for iPhone17,3 / iOS 27.2.1 (24B156).
 *
 * Absolute globals come from the exact iPhone17,3 kernelcache and must have
 * the runtime KASLR slide added before use.  The structure fields were
 * checked against the exact kernel and cross-checked with the runtime-
 * validated iPhone17,5 / 24A446 H17 layout.
 *
 * This table is intentionally separate from offsets_24b156.h, which is an
 * inherited iPad16,1 profile and is not valid for this target.
 */
typedef struct {
    uint64_t allproc;

    uint32_t proc_list_next;
    uint32_t proc_pid;
    /* Direct task-base offset used as proc + proc_task, not a pointer slot. */
    uint32_t proc_task;

    uint32_t task_map;
    uint32_t task_itk_space;

    uint32_t thread_t_tro;
    uint32_t thread_ro_proc;
    uint32_t thread_ro_task;

    uint32_t ipc_space_table;
    uint32_t ipc_entry_object;
    uint32_t ipc_port_kobject;
    uint32_t ipc_entry_size;
} KRWPhone17_3_24B156PreflightOffsets;

static const KRWPhone17_3_24B156PreflightOffsets
    kKRWPhone17_3_24B156PreflightOffsets = {
    .allproc = 0xfffffff00b858380ULL,

    .proc_list_next = 0x0,
    .proc_pid = 0x60,
    .proc_task = 0x768,

    .task_map = 0x28,
    .task_itk_space = 0x310,

    .thread_t_tro = 0x418,
    .thread_ro_proc = 0x18,
    .thread_ro_task = 0x28,

    .ipc_space_table = 0x48,
    .ipc_entry_object = 0x0,
    .ipc_port_kobject = 0x50,
    .ipc_entry_size = 0x18,
};

#endif
