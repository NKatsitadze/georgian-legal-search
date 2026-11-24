"""The 7 laws in v1 (IDs confirmed by Nika on 2026-11-24). See docs/matsne-structure.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Law:
    law_id: str
    matsne_id: int
    number: str  # document number on matsne, used to check we parsed the right document
    title: str  # Georgian short title
    markup: str  # "old" or "structured" (see docs/matsne-structure.md)


LAWS = {
    law.law_id: law
    for law in [
        Law("labor-code", 1155567, "4113-რს", "საქართველოს შრომის კოდექსი", "old"),
        Law("tax-code", 1043717, "3591", "საქართველოს საგადასახადო კოდექსი", "old"),
        Law("civil-code", 31702, "786", "საქართველოს სამოქალაქო კოდექსი", "old"),
        Law("admin-offences-code", 28216, "161", "საქართველოს ადმინისტრაციულ სამართალდარღვევათა კოდექსი", "old"),
        Law("consumer-rights", 5420598, "1455-VIIIმს-Xმპ", "მომხმარებლის უფლებების დაცვის შესახებ", "structured"),
        Law("personal-data", 5827307, "3144-XIმს-Xმპ", "პერსონალურ მონაცემთა დაცვის შესახებ", "structured"),
        Law("entrepreneurs", 5230186, "875-Vრს-Xმპ", "მეწარმეთა შესახებ", "structured"),
    ]
}
