/* A stand-in for macOS's <mach/mach.h> (see ../mach-o/loader.h). */
#pragma once
#include <stdint.h>
typedef int vm_prot_t;
typedef int kern_return_t;
typedef unsigned int natural_t;
typedef natural_t mach_msg_type_number_t;
typedef natural_t mach_port_t;
typedef mach_port_t vm_map_t;
typedef uint64_t mach_vm_address_t;
typedef uint64_t mach_vm_size_t;
typedef int *vm_region_recurse_info_t;
typedef struct {
    vm_prot_t protection; vm_prot_t max_protection; unsigned int inheritance; uint64_t offset;
    unsigned int user_tag; unsigned int pages_resident; unsigned int pages_shared_now_private;
    unsigned int pages_swapped_out; unsigned int pages_dirtied; unsigned int ref_count;
    unsigned short shadow_depth; unsigned char external_pager; unsigned char share_mode;
    int is_submap; int behavior; uint32_t object_id; unsigned short user_wired_count;
    unsigned int pages_reusable; uint64_t object_id_full;
} vm_region_submap_info_data_64_t;
#define VM_REGION_SUBMAP_INFO_COUNT_64 ((mach_msg_type_number_t)(sizeof(vm_region_submap_info_data_64_t) / sizeof(natural_t)))
#define VM_PROT_WRITE 0x2
#define VM_PROT_EXECUTE 0x4
#define VM_PROT_ALL 0x7
#define KERN_SUCCESS 0
#define KERN_INVALID_ADDRESS 1
mach_port_t mach_task_self(void);
