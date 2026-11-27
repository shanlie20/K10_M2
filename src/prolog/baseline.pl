:- use_module(library(http/json)).

main :-
    current_prolog_flag(argv, [Kb, Abox, Skenario | Kueri]),
    atom_json_dict(Skenario, Fakta, [value_string_as(atom)]),
    with_output_to(user_error, (
        consult(Kb),
        consult(Abox),
        maplist(tambah_fakta, Fakta),
        maplist(jalankan_kueri, Kueri, Hasil)
    )),
    json_write_dict(current_output, Hasil, [width(0)]),
    nl.

tambah_fakta([Subjek, Predikat, Objek]) :-
    Fakta = triple(Subjek, Predikat, Objek),
    ( call(Fakta) -> true ; assertz(Fakta) ).

jalankan_kueri(Teks, _{kueri:Teks, solusi:Solusi}) :-
    read_term_from_atom(Teks, Kueri, [syntax_errors(error)]),
    must_be(compound, Kueri),
    ( kueri_sah(Kueri)
    -> findall(Term, (
        call(Kueri),
        term_string(Kueri, Term, [quoted(true), numbervars(true)])
    ), Daftar),
       sort(Daftar, Solusi)
    ; throw(error(domain_error(klasifikasi, Kueri), _))
    ).

kueri_sah(classify(_, _)).
kueri_sah(relasi(_, _, _)).
