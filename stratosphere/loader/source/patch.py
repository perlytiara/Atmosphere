#!python3

import os


def replace_once(content, search, replace):
    if search in content:
        return content.replace(search, replace, 1)
    assert replace in content, f'Pattern "{search}" not found'
    return content


def insert_after_once(content, anchor, insertion):
    if insertion in content:
        return content
    assert anchor in content, f'Anchor "{anchor}" not found'
    return content.replace(anchor, anchor + insertion, 1)


def patch_ldr_process_creation(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    content = replace_once(
        content,
        """#include "ldr_ro_manager.hpp"

namespace ams::ldr {""",
        """#include "ldr_ro_manager.hpp"
#include "oc/oc_loader.hpp"

namespace ams::ldr {""",
    )

    content = insert_after_once(
        content,
        "        NsoHeader g_nso_headers[Nso_Count];\n",
        """
        /* Pcv/Ptm check cache. */
        bool g_is_pcv;
        bool g_is_ptm;
""",
    )

    content = replace_once(
        content,
        """            R_UNLESS(meta->aci->program_id <= meta->acid->program_id_max, ldr::ResultInvalidProgramId());

            /* Validate the kernel capabilities. */""",
        """            R_UNLESS(meta->aci->program_id <= meta->acid->program_id_max, ldr::ResultInvalidProgramId());

            /* Check if nca is pcv or ptm */
            g_is_pcv = meta->aci->program_id == ncm::SystemProgramId::Pcv;
            g_is_ptm = meta->aci->program_id == ncm::SystemProgramId::Ptm;

            /* Validate the kernel capabilities. */""",
    )

    content = replace_once(
        content,
        """                LocateAndApplyIpsPatchesToModule(nso_header->module_id, map_address, nso_size);
            }""",
        """                LocateAndApplyIpsPatchesToModule(nso_header->module_id, map_address, nso_size);

                /* Apply pcv and ptm patches. */
                if (g_is_pcv)
                    oc::pcv::Patch(map_address, nso_size);
                if (g_is_ptm)
                    oc::ptm::Patch(map_address, nso_size);
            }""",
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def patch_ldr_meta(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    search_replace_pairs = [
        (
            """        Result ValidateAcidSignature(Meta *meta) {
            /* Loader did not check signatures prior to 10.0.0. */""",
            """        Result ValidateAcidSignature(Meta *meta) {
            R_SUCCEED();
            /* Loader did not check signatures prior to 10.0.0. */""",
        ),
        (
            """        Result ValidateAcidSignature(Meta *meta, ncm::ContentMetaPlatform platform, bool unk_unused) {
            /* Loader did not check signatures prior to 10.0.0. */""",
            """        Result ValidateAcidSignature(Meta *meta, ncm::ContentMetaPlatform platform, bool unk_unused) {
            R_SUCCEED();
            /* Loader did not check signatures prior to 10.0.0. */""",
        ),
    ]

    for search, replace in search_replace_pairs:
        if search in content or replace in content:
            content = replace_once(content, search, replace)
            break
    else:
        raise AssertionError("ValidateAcidSignature pattern not found")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    dir_path = os.path.dirname(__file__)
    patch_ldr_process_creation(os.path.join(dir_path, "ldr_process_creation.cpp"))
    patch_ldr_meta(os.path.join(dir_path, "ldr_meta.cpp"))


if __name__ == "__main__":
    main()
