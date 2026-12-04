"""The laws in the dataset. The first 7 are v1 (IDs confirmed by Nika on 2026-11-24); batch 1 added 6 more and
batch 2 the big codes (chosen by Nika on 2026-12-01; numbers read from each matsne page). See docs/matsne-structure.md.
A law is added here only together with its processed data: the daily job (update.py) rebuilds every law listed."""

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
        # batch 1 (2026-12-01)
        Law("state-pensions", 27946, "2442", "სახელმწიფო პენსიის შესახებ", "old"),
        Law("funded-pensions", 4280127, "3303-რს", "დაგროვებითი პენსიის შესახებ", "structured"),
        Law("road-traffic", 2169396, "1830-რს", "საგზაო მოძრაობის შესახებ", "structured"),
        Law("aliens", 2278806, "2045-IIს",
            "უცხოელთა და მოქალაქეობის არმქონე პირთა სამართლებრივი მდგომარეობის შესახებ", "structured"),
        Law("enforcement", 18442, "1908", "სააღსრულებო წარმოებათა შესახებ", "old"),
        Law("constitution", 30346, "786", "საქართველოს კონსტიტუცია", "old"),
        # batch 2 (big codes, one at a time)
        Law("criminal-code", 16426, "2287", "საქართველოს სისხლის სამართლის კოდექსი", "old"),
        Law("criminal-procedure", 90034, "1772", "საქართველოს სისხლის სამართლის საპროცესო კოდექსი", "old"),
        Law("civil-procedure", 29962, "1106", "საქართველოს სამოქალაქო საპროცესო კოდექსი", "old"),
        Law("general-admin-code", 16270, "2181", "საქართველოს ზოგადი ადმინისტრაციული კოდექსი", "old"),
    ]
}
