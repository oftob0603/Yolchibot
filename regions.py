# -*- coding: utf-8 -*-
"""
O'zbekiston Respublikasi viloyatlari, Qoraqalpog'iston Respublikasi va
Toshkent shahri hamda ularning tuman/shaharlari ro'yxati.

Har bir viloyat: (nomi, [tuman/shaharlar ro'yxati])
"""

REGIONS = [
    (
        "Toshkent shahri",
        [
            "Bektemir tumani", "Chilonzor tumani", "Mirobod tumani",
            "Mirzo Ulug'bek tumani", "Olmazor tumani", "Sergeli tumani",
            "Shayxontohur tumani", "Uchtepa tumani", "Yakkasaroy tumani",
            "Yangihayot tumani", "Yashnobod tumani", "Yunusobod tumani",
        ],
    ),
    (
        "Toshkent viloyati",
        [
            "Nurafshon shahri", "Olmaliq shahri", "Angren shahri", "Bekobod shahri",
            "Chirchiq shahri", "Ohangaron shahri", "Yangiyo'l shahri",
            "Bekobod tumani", "Bo'stonliq tumani", "Bo'ka tumani", "Chinoz tumani",
            "Qibray tumani", "Oqqo'rg'on tumani", "Ohangaron tumani", "Parkent tumani",
            "Pskent tumani", "Quyi Chirchiq tumani", "O'rtachirchiq tumani",
            "Toshkent tumani", "Yangiyo'l tumani", "Yuqori Chirchiq tumani",
            "Zangiota tumani",
        ],
    ),
    (
        "Andijon viloyati",
        [
            "Andijon shahri", "Xonobod shahri",
            "Oltinko'l tumani", "Andijon tumani", "Asaka tumani", "Baliqchi tumani",
            "Buloqboshi tumani", "Bo'ston tumani", "Izboskan tumani", "Jalaquduq tumani",
            "Marhamat tumani", "Paxtaobod tumani", "Qo'rg'ontepa tumani",
            "Ulug'nor tumani", "Xo'jaobod tumani", "Shahrixon tumani",
        ],
    ),
    (
        "Buxoro viloyati",
        [
            "Buxoro shahri", "Kogon shahri",
            "Buxoro tumani", "G'ijduvon tumani", "Jondor tumani", "Kogon tumani",
            "Qorako'l tumani", "Qoraulpozor tumani", "Olot tumani", "Peshku tumani",
            "Romitan tumani", "Shofirkon tumani", "Vobkent tumani",
        ],
    ),
    (
        "Farg'ona viloyati",
        [
            "Farg'ona shahri", "Qo'qon shahri", "Marg'ilon shahri", "Quvasoy shahri",
            "Buvayda tumani", "Dang'ara tumani", "Farg'ona tumani", "Furqat tumani",
            "Qo'shtepa tumani", "Quva tumani", "Rishton tumani", "So'x tumani",
            "Toshloq tumani", "Uchko'prik tumani", "O'zbekiston tumani",
            "Oltiariq tumani", "Yazyavon tumani", "Bag'dod tumani", "Beshariq tumani",
        ],
    ),
    (
        "Jizzax viloyati",
        [
            "Jizzax shahri",
            "Arnasoy tumani", "Baxmal tumani", "Do'stlik tumani", "Forish tumani",
            "G'allaorol tumani", "Sharof Rashidov tumani", "Mirzacho'l tumani",
            "Paxtakor tumani", "Yangiobod tumani", "Zomin tumani", "Zafarobod tumani",
            "Zarbdor tumani",
        ],
    ),
    (
        "Namangan viloyati",
        [
            "Namangan shahri",
            "Chust tumani", "Chortoq tumani", "Kosonsoy tumani", "Mingbuloq tumani",
            "Namangan tumani", "Norin tumani", "Pop tumani", "To'raqo'rg'on tumani",
            "Uychi tumani", "Davlatobod tumani", "Uchqo'rg'on tumani",
            "Yangiqo'rg'on tumani",
        ],
    ),
    (
        "Navoiy viloyati",
        [
            "Navoiy shahri", "Zarafshon shahri",
            "Konimex tumani", "Karmana tumani", "Qiziltepa tumani", "Xatirchi tumani",
            "Navbahor tumani", "Nurota tumani", "Tomdi tumani", "Uchquduq tumani",
        ],
    ),
    (
        "Qashqadaryo viloyati",
        [
            "Qarshi shahri", "Shahrisabz shahri",
            "Dehqonobod tumani", "G'uzor tumani", "Kasbi tumani", "Kitob tumani",
            "Koson tumani", "Mirishkor tumani", "Muborak tumani", "Nishon tumani",
            "Chiroqchi tumani", "Ko'kdala tumani", "Qarshi tumani", "Shahrisabz tumani",
            "Qamashi tumani", "Yakkabog' tumani",
        ],
    ),
    (
        "Samarqand viloyati",
        [
            "Samarqand shahri", "Kattaqo'rg'on shahri",
            "Bulung'ur tumani", "Ishtixon tumani", "Jomboy tumani",
            "Kattaqo'rg'on tumani", "Qo'shrabot tumani", "Narpay tumani",
            "Nurobod tumani", "Oqdaryo tumani", "Paxtachi tumani", "Payariq tumani",
            "Pastdarg'om tumani", "Samarqand tumani", "Toyloq tumani", "Urgut tumani",
        ],
    ),
    (
        "Sirdaryo viloyati",
        [
            "Guliston shahri", "Shirin shahri", "Yangiyer shahri",
            "Oqoltin tumani", "Boyovut tumani", "Guliston tumani", "Xovos tumani",
            "Mirzaobod tumani", "Sayxunobod tumani", "Sardoba tumani",
            "Sirdaryo tumani",
        ],
    ),
    (
        "Surxondaryo viloyati",
        [
            "Termiz shahri",
            "Angor tumani", "Bandixon tumani", "Boysun tumani", "Denov tumani",
            "Jarqo'rg'on tumani", "Qiziriq tumani", "Qumqo'rg'on tumani",
            "Muzrabot tumani", "Sariosiyo tumani", "Sherobod tumani",
            "Sho'rchi tumani", "Termiz tumani", "Uzun tumani", "Oltinsoy tumani",
        ],
    ),
    (
        "Xorazm viloyati",
        [
            "Urganch shahri", "Xiva shahri",
            "Bog'ot tumani", "Gurlan tumani", "Xonqa tumani", "Hazorasp tumani",
            "Xiva tumani", "Qo'shko'pir tumani", "Shovot tumani",
            "Tuproqqal'a tumani", "Urganch tumani", "Yangiariq tumani",
            "Yangibozor tumani",
        ],
    ),
    (
        "Qoraqalpog'iston Respublikasi",
        [
            "Nukus shahri",
            "Amudaryo tumani", "Beruniy tumani", "Chimboy tumani",
            "Ellikqal'a tumani", "Kegeyli tumani", "Mo'ynoq tumani", "Nukus tumani",
            "Qonliko'l tumani", "Qorao'zak tumani", "Qo'ng'irot tumani",
            "Shumanay tumani", "Taxtako'pir tumani", "To'rtko'l tumani",
            "Xo'jayli tumani", "Taxiatosh tumani", "Bo'zatov tumani",
        ],
    ),
]
