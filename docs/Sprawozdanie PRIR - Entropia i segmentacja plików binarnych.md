Entropia i segmentacja plików binarnych

Sprawozdanie PRIR - Projekt 16 (C05)

Mariusz Gosławski, Krzysztof Śliwiński, Informatyka, studia stacjonarne, specjalność Cyberbezpieczeństwo

# Informacje o dokumencie

**TODO**: usunąć przed oddaniem

| Przedmiot      | Programowanie równoległe i rozproszone                |
| -------------- | ----------------------------------------------------- |
| Temat          | nr 16 – Entropia i segmentacja plików binarnych (C05) |
| Rok akademicki | 2026/2027                                             |
| Repozytorium   | <https://github.com/NoMariusz/project-prir-entropy>   |

Oznaczenia: **Co tu wpisać:** – wskazówka do usunięcia; **Przykładowa treść:** – tekst do poprawienia; **\[DO UZUPEŁNIENIA\]** – brakujące dane.

# Podział pracy

**TODO**: usunąć przed oddaniem

| Zadanie                                         | Osoba                   |
| ----------------------------------------------- | ----------------------- |
| Przygotowanie Repozytorium (README.md)          | MG                      |
| Generator plików testowych                      | MG                      |
| Wersja referencyjna (sekwencyjna)               | MG                      |
| Wersja OpenMP                                   | MG                      |
| Wersja MPI                                      | KŚ                      |
| Wersja CUDA lub OpenCL                          | KŚ                      |
| Wykresy                                         | KŚ                      |
| Sprawozdanie: rozdziały 1–3                     | MG                      |
| Sprawozdanie: rozdział 4                        | każdy dla swoich wersji |
| Sprawozdanie: rozdziały 5–8, w tym podsumowanie | KŚ                      |
| Prezentacja                                     | MG/KŚ                   |

SPIS TREŚCI

[Informacje o dokumencie 1](#informacje-o-dokumencie)

[Podział pracy 1](#podział-pracy)

[1\. Wstęp 2](#1-wstęp)

[1.1 Opis problemu 3](#11-opis-problemu)

[1.2 Entropia Shannona 3](#12-entropia-shannona)

[1.3 Zastosowania analizy entropii 3](#13-zastosowania-analizy-entropii)

[2\. Cel i zakres projektu 4](#2-cel-i-zakres-projektu)

[2.1 Cel projektu 5](#21-cel-projektu)

[2.2 Zakres 5](#22-zakres)

[3\. Założenia 6](#3-założenia)

[3.1 Dane wejściowe i parametry 7](#31-dane-wejściowe-i-parametry)

[3.2 Reguły liczenia okien 7](#32-reguły-liczenia-okien)

[3.3 Wykrywanie zmian 8](#33-wykrywanie-zmian)

[3.4 Przyrostowa aktualizacja histogramu (rozszerzenie) 8](#34-przyrostowa-aktualizacja-histogramu-rozszerzenie)

[3.5 Format wyniku 9](#35-format-wyniku)

[3.6 Dobór parametrów okna i progu 10](#36-dobór-parametrów-okna-i-progu)

[4\. Implementacje 10](#4-implementacje)

[4.1 Wersja referencyjna 11](#41-wersja-referencyjna)

[4.2 Wersja OpenMP 16](#42-wersja-openmp)

[4.3 Wersja MPI 16](#43-wersja-mpi)

[4.4 Wersja CUDA 16](#44-wersja-cuda)

[5\. Testy poprawności 17](#5-testy-poprawności)

[5.1 Pliki testowe 17](#51-pliki-testowe)

[5.2 Sposób porównania 17](#52-sposób-porównania)

[5.3 Wyniki testów i różnice między wersjami 17](#53-wyniki-testów-i-różnice-między-wersjami)

[6\. Metodyka pomiarów 18](#6-metodyka-pomiarów)

[6.1 Sprzęt i oprogramowanie 18](#61-sprzęt-i-oprogramowanie)

[6.2 Sposób pomiaru 18](#62-sposób-pomiaru)

[6.3 Plan eksperymentów 18](#63-plan-eksperymentów)

[6.4 Miary 19](#64-miary)

[7\. Wyniki 19](#7-wyniki)

[7.1 Przykładowy wynik programu 19](#71-przykładowy-wynik-programu)

[7.2 OpenMP i MPI 19](#72-openmp-i-mpi)

[7.3 CUDA lub OpenCL 19](#73-cuda-lub-opencl)

[7.4 Tryb przyrostowy 19](#74-tryb-przyrostowy)

[7.5 Zestawienie wersji 19](#75-zestawienie-wersji)

[8\. Wnioski i podsumowanie 20](#8-wnioski-i-podsumowanie)

# 1. Wstęp

## 1.1 Opis problemu

Każdy plik to ciąg bajtów. Plik może mieć w środku części o różnej budowie, na przykład nagłówek, zwykły tekst, obszar wypełniony zerami albo dane skompresowane. Te części zwykle nie są nigdzie opisane i nie widać ich gołym okiem.

Prosty sposób, żeby je znaleźć, to podzielić plik na kolejne okna o stałej długości i w każdym oknie policzyć entropię rozkładu bajtów. Entropia mówi, jak bardzo zróżnicowane są bajty w oknie. Gdy entropia sąsiednich okien wyraźnie się różni, w tym miejscu najpewniej kończy się jedna część pliku i zaczyna druga.

Program z tego projektu robi dokładnie to. Wynikiem jest wykres entropii względem pozycji w pliku oraz lista miejsc, w których entropia zmienia się bardziej niż zadany próg. Program wskazuje tylko, gdzie są granice. Nie rozpoznaje, czym są obszary między nimi.

Sama wysoka entropia nie dowodzi, że plik jest złośliwy lub zaszyfrowany. Oznacza tylko, że bajty w oknie są rozłożone równomiernie. Tak samo wyglądają zwykłe pliki ZIP, JPEG czy MP4.

Liczenie histogramów dla dużego pliku to dużo prostej pracy na każdym bajcie. Okna można jednak liczyć niezależnie od siebie, więc to zadanie dobrze nadaje się do zrównoleglenia. Dlatego program powstał w czterech wersjach: sekwencyjnej, OpenMP, MPI oraz CUDA lub OpenCL.

## 1.2 Entropia Shannona

Dla okna o długości n bajtów liczymy histogram c₀ … c₂₅₅, czyli ile razy wystąpił każdy z 256 możliwych bajtów. Udział bajtu i to pᵢ = cᵢ / n. Entropia okna:  
H(X) = -\sum\_{i=1}^{255} pᵢ \log_2 pᵢ
Składniki z pᵢ = 0 pomijamy, a wynik jest w bitach na bajt, od 0 do 8.

| Zawartość okna                         | Entropia (bit/bajt) |
| -------------------------------------- | ------------------- |
| jeden powtarzany bajt, np. same zera   | 0                   |
| dwa różne bajty, każdy w połowie okna  | 1                   |
| 16 różnych bajtów, każdy równie często | 4                   |
| zwykły tekst                           | ok. 4–5             |
| dane skompresowane lub zaszyfrowane    | blisko 8            |

## 1.3 Zastosowania analizy entropii

Wykres entropii pliku to popularne narzędzie w analizie plików binarnych, zwłaszcza w cyberbezpieczeństwie. Kilka typowych zastosowań:

- Analiza oprogramowania układowego (firmware). Obraz pamięci urządzenia często składa się z kilku sklejonych części: programu rozruchowego, skompresowanego systemu plików i pustych obszarów. Wykres entropii szybko pokazuje, gdzie te części się zaczynają. Taką funkcję ma na przykład narzędzie binwalk.
- Wstępna analiza złośliwego oprogramowania. Programy spakowane lub zaszyfrowane mają długie obszary o entropii bliskiej 8. To sygnał, że kod trzeba najpierw rozpakować, ale jeszcze nie dowód, że program jest groźny.
- Informatyka śledcza. Na dysku lub w pliku można szukać obszarów zaszyfrowanych albo ukrytych danych doklejonych na końcu pliku.
- Wybór metody kompresji. Obszary o wysokiej entropii są już skompresowane i nie opłaca się ich kompresować ponownie.

We wszystkich tych przypadkach entropia jest tylko pierwszym krokiem. Wskazuje miejsca warte uwagi, a ostateczną ocenę trzeba wykonać innymi metodami.

# 2. Cel i zakres projektu

## 2.1 Cel projektu

Celem projektu jest przygotowanie programu, który dzieli plik na okna, w każdym oknie liczy entropię rozkładu bajtów i wskazuje miejsca, w których entropia wyraźnie się zmienia. Dodatkowo zapewnia on obsługę końcowego niepełnego okna i pomija składniki histogramu o zerowym prawdopodobieństwie.

Program powstał w czterech wersjach:

- sekwencyjnej, która jest wersją referencyjną i wzorcem do testów,
- OpenMP, z obliczeniami na wielu wątkach jednego procesora,
- MPI, z obliczeniami w wielu procesach, także na kilku komputerach,
- CUDA lub OpenCL, z obliczeniami na karcie graficznej.

Wszystkie wersje mają te same parametry, przetwarzają te same pliki i zapisują wynik w tym samym formacie. Dzięki temu można porównać wyniki okno po oknie i zmierzyć, ile zyskujemy na równoległości.

Ponadto celem projektu jest analiza uzyskanych wyników i porównanie przygotowanych wersji w ramach niniejszego sprawozdania. Uzyskane wyniki w ramach projektu powinny dostarczyć odpowiedzi na poniższe pytania (odpowiedzi w rozdziale 8):

1. Czy wszystkie wersje dają ten sam wynik co wersja referencyjna?
2. Ile przyspieszają wersje równoległe, gdy doliczymy odczyt pliku, przesyłanie danych i komunikację?
3. Czy zmiany entropii pokazują granice segmentów doklejonych do pliku i jak dokładnie?

## 2.2 Zakres

W zakresie projektu są:

- program wiersza poleceń w czterech wersjach: referencyjnej, OpenMP, MPI oraz CUDA lub OpenCL,
- okna o stałej długości i stałym kroku oraz stały próg zmiany,
- obsługa przypadków brzegowych: pusty plik, plik krótszy od okna, ostatnie niepełne okno,
- rozszerzenie dla zespołu dwuosobowego: przyrostowa aktualizacja histogramu (opis w 3.4),
- generator plików testowych o znanej zawartości i znanych granicach segmentów,
- testy poprawności każdej wersji względem wersji referencyjnej,
- pomiary czasu, przyspieszenia, efektywności i przepustowości oraz wykresy.

Poza zakresem projektu są:

- rozpoznawanie rodzaju danych w oknie (tekst, kod, obraz itp.),
- ocena, czy plik jest złośliwy lub zaszyfrowany,
- adaptacyjny krok okna (drugie możliwe rozszerzenie z karty tematu),
- interfejs graficzny (program obsługuje się z wiersza poleceń).

# 3. Założenia

## 3.1 Dane wejściowe i parametry

Wejściem jest dowolny plik, w dowolnym formacie, który program czyta jako ciąg bajtów. Do testów i pomiarów używamy plików z generatora (opis w 5.1) oraz dwóch prawdziwych plików: lorem_ipsum.txt (tekst) i only_text.pdf (dokument PDF).

Każda wersja to osobny program z tymi samymi parametrami, np.:

entropy_seq --input plik.bin --window 4096 --step 4096 --threshold 1.0

| Parametr     | Znaczenie                                                 | Domyślnie |
| ------------ | --------------------------------------------------------- | --------- |
| \--input     | ścieżka do pliku                                          | wymagany  |
| \--window    | długość okna **W** w bajtach                              | 4096      |
| \--step      | krok okna **S** w bajtach                                 | 4096      |
| \--threshold | próg zmiany entropii (bit/bajt)                           | 1.0       |
| \--mode      | full – histogram od zera, incremental – przyrostowo (3.4) | full      |
| \--out       | katalog na wyniki                                         | ./results |

Program sprawdza parametry przed rozpoczęciem pracy:

- W ≥ 1,
- 1 ≤ S ≤ W, więc okna nie mają przerw między sobą i każdy bajt pliku trafia do co najmniej jednego okna,
- próg ≥ 0,
- nieznany parametr albo parametr bez wartości to błąd.

Kody wyjścia:

- 0 – sukces
- 1 – błędne parametry (komunikat na stderr)
- 2 – błąd odczytu pliku lub zapisu wyników.

Parametry dodatkowe poszczególnych wersji (liczba wątków, liczba procesów, rozmiar bloku GPU) opisuje rozdział 4.

## 3.2 Reguły liczenia okien

Plik ma N bajtów, okno ma długość W, a krok wynosi S.

- Okno pełne nr k obejmuje bajty od k·S do k·S + W − 1. Pełnych okien jest F = ((N − W) / S) + 1, gdy N ≥ W, a w przeciwnym razie F = 0.
- Okno niepełne (najwyżej jedno) powstaje, gdy ostatnie pełne okno nie sięga końca pliku. Zaczyna się w bajcie F·S i obejmuje resztę pliku. Gdy plik jest krótszy od okna, jest to jedyne okno. Entropię okna niepełnego liczymy z dostępnych bajtów, a okno oznaczamy w wyniku jako niepełne.
- Pusty plik nie ma okien. Pliki wynikowe zawierają wtedy tylko nagłówki.
- Gdy S < W, okna na siebie nachodzą i ten sam bajt należy do kilku okien. Gdy S = W, okna leżą jedno za drugim.

Przykład: N = 10 000, W = S = 4096 daje pełne okna 0 (bajty 0–4095) i 1 (4096–8191) oraz okno niepełne nr 2 od bajtu 8192 o długości 1808.

Entropię każdego okna liczymy tak samo we wszystkich wersjach:

- histogram zawiera liczby całkowite, więc we wszystkich wersjach jest identyczny,
- obliczenia wykonujemy w typie double, a składniki z cᵢ = 0 pomijamy,
- sumujemy po i rosnąco od 0 do 255, bo inna kolejność dodawania liczb zmiennoprzecinkowych może dać minimalnie inny wynik,
- wersje sekwencyjna i OpenMP są kompilowane bez opcji -ffast-math, ponieważ ta opcja pozwala kompilatorowi zmienić kolejność sumowania.

## 3.3 Wykrywanie zmian

- Zmiana występuje między oknem k a k + 1, gdy |H(k+1) − H(k)| > próg. Pozycją zmiany jest początek okna k + 1.
- Różnica równa progowi nie jest zmianą.
- Porównujemy tylko okna pełne. Okno niepełne pomijamy, bo jest krótsze i jego entropia nie jest porównywalna z sąsiadem.
- Program wskazuje granicę z dokładnością do kroku S. Prawdziwa granica leży zwykle wewnątrz któregoś okna, więc wykryta pozycja może się od niej różnić najwyżej o mniej więcej długość okna. Mniejszy krok pozwala dokładniej wskazać granicę, ale wymaga liczenia większej liczby okien.
- Przy nachodzących oknach (S < W) entropia zmienia się łagodniej, bo okno przechodzi przez granicę stopniowo. Jedna granica może wtedy dać kilka zmian w sąsiednich pozycjach albo żadnej, jeśli każdy pojedynczy skok jest mniejszy od progu. Wpływ tego ograniczamy doborem progu.
- Wykrywanie zmian to jedno przejście po tablicy F liczb, więc jest bardzo tanie. Wszystkie wersje wykonują je sekwencyjnie tą samą funkcją na gotowej tablicy entropii. Zrównoleglamy tylko histogramy i entropię.

Przykład: dla kolejnych okien o entropii 4,5; 4,6; 7,9; 7,9 i progu 1,0 jedyna zmiana jest między oknami nr 1 i 2 (różnica 3,3), w pozycji 2·S.

## 3.4 Przyrostowa aktualizacja histogramu (rozszerzenie)

Gdy okno przesuwa się o krok mniejszy od swojej długości, część bajtów zostaje w oknie. Zamiast liczyć histogram od zera, odejmujemy bajty, które wypadły z okna, i dodajemy te, które weszły. Entropię liczymy dalej z całego histogramu, więc wynik musi być identyczny jak przy liczeniu od zera. Tryb włącza parametr --mode incremental. Jednak przy użyciu tego trybu zysk czasu może pojawić się tylko przy S wyraźnie mniejszym od W.

## 3.5 Format wyniku

entropia.csv – jeden wiersz na okno.

okno,poczatek,dlugosc,entropia,niepelne

0,0,4096,7.735312384543,0

1,1024,4096,7.961076792262,0

2,2048,4096,7.809322583805,0

3,3072,4096,7.365390706299,0

4,4096,4096,6.821844878775,0

zmiany.csv – (lista zmian przekraczających ustalony próg) pozycja zmiany w bajtach, entropia przed i po.

pozycja,entropia_przed,entropia_po,roznica

183296,6.347664566236,5.165865850681,1.181798715555

366592,7.145766749499,5.862761187348,1.283005562151

367616,5.862761187348,3.717886939667,2.144874247681

czasy.csv – czasy trwania poszczególnych etapów:

etap,czas_s

odczyt,0.000834

obliczenia,0.017739

wykrywanie_zmian,0.000001

zapis,0.000940

calosc,0.019514

Poniżej opis poszczególnych etapów:

| **Etap**         | **Co obejmuje**                                              |
| ---------------- | ------------------------------------------------------------ |
| odczyt           | wczytanie całego pliku do pamięci                            |
| obliczenia       | histogramy i entropia wszystkich okien, czyli rdzeń obliczeń |
| wykrywanie_zmian | porównanie sąsiednich okien                                  |
| zapis            | zapis plików CSV                                             |
| calosc           | cały program od odczytu do zapisu                            |

W przypadku tego pliku z wynikami, dokładnej analizie poddany zostanie jedynie czas "obliczenia", lub "całość", jako że to na jego wartość będzie wpływać zrównoleglanie, które w tym projekcie ma dotyczyć obliczeń entropi (w tym budowania histogramów i dzielenia). "wykrywanie_zmian", lub operacje odczytu zapisu nie są celem zrównoleglania.  
Powód dla którego umieszczono czasy innych etapów jest spełnienie wymogów z sekcji "Czas i skalowanie" wytycznych projektu.

## 3.6 Dobór parametrów okna i progu

Wynik programu zależy od trzech parametrów, a każdy z nich coś daje i coś kosztuje:

- Długość okna W - Krótkie okno pokazuje drobne zmiany, ale entropia jest mniej dokładna, bo okno ma mało bajtów. Okno krótsze niż 256 B nigdy nie osiągnie entropii 8, nawet dla danych losowych. Długie okno daje stabilny wynik, ale rozmywa małe obszary i gorzej wskazuje granice.
- Krok S - Mniejszy krok dokładniej wskazuje granice, ale liczba okien rośnie mniej więcej W/S razy, a z nią czas obliczeń. Tu właśnie może pomóc tryb przyrostowy (3.4).
- Próg (treshold) - Niski próg wykrywa też drobne wahania, czyli daje fałszywe zmiany. Wysoki próg może pominąć granice między podobnymi obszarami, np. tekstem i kodem.

Jako wartości domyślne przyjęliśmy W = S = 4096 B i próg 1,0 bit/bajt. 4096 B to typowy rozmiar strony pamięci i sektora dysku, a jednocześnie to wystarczająco dużo bajtów, żeby entropia danych losowych była bliska 8.

# 4. Implementacje

## 4.1 Wersja referencyjna

Język: C++17, kompilator g++ 11.4, flagi "-std=c++17 -O2 -Wall –Wextra".

Wersja referencyjna to najprostsza wersja programu, a jej wyniki są wzorcem dla pozostałych. Kod jest podzielony na dwa pliki:

- seq/main.cpp – funkcja main, która wywołuje kolejne etapy i mierzy ich czas,
- common/entropy_common.hpp – kod wspólny z wersją OpenMP: odczyt parametrów i pliku, podział na okna, entropia, wykrywanie zmian i zapis plików CSV.

Najważniejsze decyzje:

| **Decyzja**                                             | **Powód**                                                                                                                                                                |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Cały plik w pamięci zamiast czytania porcjami           | Najprostszy kod. Okna mogą na siebie nachodzić, a przy czytaniu porcjami trzeba by pilnować bajtów na granicach porcji. Aczkolwiek plik musi się zmieścić w pamięci RAM. |
| Okno niepełne zawsze liczone od zera                    | Ma inną długość, więc przyrostowe poprawianie histogramu nie ma sensu. To tylko jedno okno.                                                                              |
| Kompilacja bez -ffast-math                              | Ta opcja pozwala zmienić kolejność sumowania, a wynik ma być powtarzalny bit w bit. Aczkolwiek obliczenia mogą być nieco wolniejsze.                                     |
| Wynik okna zapisywany pod numerem okna (entropies\[k\]) | Kolejność liczenia okien nie wpływa na wynik. W wersjach równoległych każdy wątek pisze do innych komórek.                                                               |

Działanie programu:
`flowchart TD
    A["parse_args<br/>odczyt i sprawdzenie parametrów"] -->|błąd| X1["kod wyjścia 1"]
    A --> B["read_file<br/>cały plik do pamięci (N bajtów)"]
    B -->|błąd| X2["kod wyjścia 2"]
    B --> C["full_count<br/>liczba pełnych okien F"]
    C --> D{"--mode"}
    D -->|full| E1["compute_range<br/>każde okno: histogram od zera"]
    D -->|incremental| E2["compute_range<br/>pierwsze okno od zera,<br/>kolejne przyrostowo"]
    E1 --> F{"has_partial?<br/>czy jest okno niepełne"}
    E2 --> F
    F -->|tak| G["entropy_of<br/>okno niepełne od zera"]
    F -->|nie| H
    G --> H["detect_changes<br/>porównanie sąsiednich pełnych okien"]
    H --> I["write_results<br/>entropia.csv, zmiany.csv"]
    I --> J["write_times<br/>czasy.csv"]`

Funkcja _main_ wykonuje te etapy po kolei. Przed i po każdym etapie odczytuje zegar _steady_clock_:

Przy odczycie pliku program wczytuje go do pamięci w trybie binarnym, więc żaden bajt nie jest zmieniany, np. przy końcach linii w systemie Windows:  
Liczenie okien i wyznaczanie czy istnieje okno niepełne jest zgodne z zasadami z punktu 3.2:

Natomiast jeśli chodzi o liczenie entropi to opiera się ona o histogram w formie "_const uint64t hist\[256\]", więc jest zmienną lokalną i zawiera 256 liczb, czyli wartośc bajtu jest od razu numerem licznika. Zgodnie z wytycznymi puste liczniki są pomijane (continue), bo log₂(0) nie istnieje:_  
, gdzie pierwsze okno zakresu ma liczony histogram od zera, a kolejne przez poprawienie histogramu. Precyzyjniej przy przejściu z okna k − 1 do okna k:

- z początku okna wypada S bajtów \[prev, prev + S),
- na końcu dochodzi S bajtów \[prev + W, prev + W + S).

Przykład dla W = 4096 i S = 1024: okno 0 to bajty 0–4095, a okno 1 to bajty 1024–5119. Program odejmuje bajty 0–1023 i dodaje bajty 4096–5119. Pozostałe 3072 bajty nie są czytane drugi raz.

Ostatnią z ważniejszych rzeczy jest wykrywanie zmian przekraczających próg. Pętla porównuje tylko pełne okna i w przypadku przekraczania progu dodawany jest wpis w "_std::vector&lt;Change&gt;_".

## 4.2 Wersja OpenMP

Język: C++17, kompilator g++ 11.4, flagi "-std=c++17 -O2 -Wall -Wextra -fopenmp".

Wersja OpenMP (omp\\main.cpp) różni się od wersji referencyjnej tylko etapem obliczenia. Odczyt pliku, liczba okien, okno niepełne, wykrywanie zmian, zapis CSV i pomiar czasu działają tak samo. Używają tych samych funkcji z common/entropy_common.hpp.

Najważniejsze decyzje:

| **Decyzja**                                                   | **Powód**                                                                                                                                                                               |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| W trybie przyrostowym ręczny podział zamiast "_parallel for_" | Wątek musi przechodzić przez swoje okna kolejno i przenosić histogram między nimi. Ręczny podział daje gwarancję ciągłego zakresu i pozwala użyć bez zmian funkcji "_compute_range_".   |
| Użycie "_schedule(static)_"                                   | Wszystkie pełne okna mają tę samą długość W, więc wymagają tyle samo pracy. Równy podział z góry wystarcza, a "_dynamic"_ pewnie dodałby tylko koszt rozdzielania zadań w czasie pracy. |
| Wynik zapisywany pod numerem okna "_(entropies\[k\]_)"        | Brak zapisu do wspólnych miejsc i niezależność wyniku od kolejności pracy wątków.                                                                                                       |
| Kod wspólny z wersją referencyjną                             | Te same funkcje dają identyczne wyniki, a różnica między wersjami to tylko kilka linii, łatwych do porównania.                                                                          |

Działanie programu:
`flowchart TD
    A["parse_args + --threads<br/>omp_set_num_threads"] --> B["read_file<br/>(sekwencyjnie)"]
    B --> C["full_count → F"]
    C --> D{"--mode"}
    D -->|full| E1["#pragma omp parallel for schedule(static)<br/>okna rozdzielone między wątki"]
    D -->|incremental| E2["#pragma omp parallel<br/>każdy wątek: ciągły zakres okien<br/>compute_range(first, end)"]
    E1 --> F["koniec regionu równoległego<br/>(niejawna bariera)"]
    E2 --> F
    F --> G["okno niepełne<br/>(sekwencyjnie)"]
    G --> H["detect_changes, write_results, write_times<br/>(sekwencyjnie)"]`

W tej wersji występuje dodatkowy paramter "_\--threads_". Gdy go nie podamy, liczbę wątków ustala OpenMP, zwykle według zmiennej "_OMP_NUM_THREADS_" albo liczby rdzeni.

W przypadku trybu pełnego (bez przyrostowej aktualizacji histogramu) pętla po oknach jest taka sama jak wewnątrz compute*range. OpenMP dzieli zakres 0 … F − 1 na mniej więcej równe, ciągłe części, po jednej na wątek. Przy 4 wątkach i F = 1000 oknach wątek 0 liczy okna 0–249, wątek 1 okna 250–499 itd. Wątki nie potrzebuję sunchronizacji podczas liczenia, bo każdy wątek zapisuje wynik do osobnej komórki z "\_entropies\[k\]*", każdy wątek ma swój histogram, a dane wejściowe z pliku są tylko czytane.

Natomiast przy przyrostowej aktualizacji histogramu, histogram okna k powstaje z histogramu okna k − 1. Wątek musi więc liczyć okna po kolei w ciągłym zakresie i przez cały czas trzymać jeden histogram. Dlatego program sam dzieli okna i wywołuje dla każdego wątku tę samą funkcję "c_ompute_rang_e", której używa wersja referencyjna:  
, więc każde okno jest liczone dokładnie raz. Przykład dla F = 10 i 3 wątków:

| **Wątek** | **first** | **end** | **Okna**   |
| --------- | --------- | ------- | ---------- |
| 0         | 0         | 3       | 0, 1, 2    |
| 1         | 3         | 6       | 3, 4, 5    |
| 2         | 6         | 10      | 6, 7, 8, 9 |

W "_compute_range_" pierwsze okno zakresu jest liczone od zera, a kolejne przyrostowo (opis w 4.1). Każdy wątek ma własny histogram jako zmienną lokalną funkcji.

## 4.3 Wersja MPI

Język: C++17, kompilator g++ 11.4 przez mpicxx, biblioteka Open MPI 4.1.2, flagi "-std=c++17 -O2 -Wall -Wextra".

Wersja MPI (mpi/main.cpp) korzysta z tych samych funkcji z common/entropy_common.hpp co wersje referencyjna i OpenMP: parse_args, full_count, has_partial, compute_range, entropy_of, detect_changes, write_results i write_times. Nowe są tylko podział pracy między procesy, dostarczenie danych i zebranie wyników.

Najważniejsze decyzje:

| **Decyzja** | **Powód** |
| ----------- | --------- |
| Proces r liczy ciągły zakres pełnych okien \[F·r/P, F·(r+1)/P) | Zakresy różnią się najwyżej o jedno okno, więc praca jest równa. Ciągły zakres pozwala użyć bez zmian funkcji "_compute_range_", także w trybie przyrostowym. |
| Proces dostaje bajty \[first·S, (end − 1)·S + W) | To jego okna razem z zakładką W − S bajtów wspólną z następnym procesem. Każde okno liczy dokładnie jeden proces, więc na granicach fragmentów nie ma podwójnych wyników. |
| Okno niepełne liczy ostatni proces | Jego fragment i tak kończy się blisko końca pliku; wystarczy go przedłużyć do bajtu N. |
| Dwa sposoby dostarczenia danych: "_--dist read_" i "_--dist send_" | Wytyczne każą wybrać i zmierzyć. "read": każdy proces czyta swój fragment przez MPI_File_read_at, więc nikt nie czyta całego pliku. "send": proces 0 czyta cały plik i wysyła fragmenty. |
| W trybie "send" MPI_Send zamiast MPI_Scatterv | Fragmenty sąsiednich procesów nakładają się o zakładkę, a standard MPI nie pozwala, by MPI_Scatterv czytał ten sam bajt bufora dwa razy. Wysyłanie punkt-punkt nie ma tego ograniczenia. |
| Zebranie wyników przez MPI_Gatherv | Proces r wysyła swoje entropie, a przesunięcie w tablicy wyników to numer jego pierwszego okna, więc każda wartość trafia pod globalny numer okna. |
| Pomiar czasu MPI_Wtime między barierami (MPI_Barrier) | Czas etapu na procesie 0 obejmuje wtedy najwolniejszy proces. Bariera kosztuje mikrosekundy, więc nie zmienia wyników. |
| Dane przesyłane porcjami po 1 GiB | Liczba elementów w funkcjach MPI jest typu int, więc jedna operacja przesyła mniej niż 2 GiB. |

Działanie programu:
`flowchart TD
    A["MPI_Init, parse_args<br/>(każdy proces)"] --> B{"--dist"}
    B -->|read| C1["MPI_File_open, MPI_File_get_size<br/>każdy proces czyta swój fragment<br/>MPI_File_read_at"]
    B -->|send| C2["proces 0 czyta cały plik<br/>MPI_Bcast(N)<br/>MPI_Send fragmentów do procesów 1…P−1"]
    C1 --> D["compute_range na lokalnym fragmencie<br/>ostatni proces: także okno niepełne"]
    C2 --> D
    D --> E["MPI_Gatherv → proces 0<br/>entropies[k] pod globalnym numerem okna"]
    E --> F["proces 0: detect_changes, write_results, write_times"]
    F --> G["MPI_Finalize"]`

Przykład podziału dla F = 10 okien, P = 3 procesów, W = 4096 i S = 1024 (zakładka 3072 B):

| **Proces** | **Okna** | **Bajty fragmentu** |
| ---------- | -------- | ------------------- |
| 0 | 0, 1, 2 | 0 – 6143 |
| 1 | 3, 4, 5 | 3072 – 9215 |
| 2 | 6, 7, 8, 9 (+ okno niepełne) | 6144 – koniec pliku |

W lokalnym buforze okno k zaczyna się w bajcie (k − first)·S, więc funkcja "_compute_range_" dostaje lokalne numery okien od 0, a wynik trafia do lokalnej tablicy. Globalną pozycję okna (k·S) odtwarza proces 0 przy zapisie, bo MPI_Gatherv układa wyniki pod globalnymi numerami okien.

Gdy procesów jest więcej niż okien, część procesów dostaje pusty zakres i wysyła zero wyników. Program działa wtedy poprawnie, co sprawdzają testy (rozdział 5).

W pliku czasy.csv dochodzą dwa etapy: "rozeslanie" (w trybie read prawie 0, bo dane czyta każdy proces sam w etapie "odczyt") i "zebranie" (MPI_Gatherv). Wszystkie pomiary MPI w tym sprawozdaniu wykonano na jednym komputerze, więc są to pomiary lokalne, a nie pomiar skalowalności klastra.

## 4.4 Wersja CUDA

Technologia i język: CUDA 12.6, C++17, kompilator nvcc z g++ 11.4 jako kompilatorem hosta, flagi "-std=c++17 -O2 -arch=sm_61" (GTX 1080). Bez "--use_fast_math", żeby log2 i dzielenie były liczone w pełnej precyzji double.

Wersja CUDA (gpu/main.cu) korzysta z funkcji hosta z common/entropy_common.hpp: parse_args, full_count, has_partial, detect_changes, write_results i write_times. Histogramy i entropię liczą dwa kernele.

Najważniejsze decyzje:

| **Decyzja** | **Powód** |
| ----------- | --------- |
| Jeden blok wątków liczy jedno okno; przy dużej liczbie okien blok liczy kolejne co gridDim.x | Okno ma zwykle kilka tysięcy bajtów, czyli tyle pracy, ile dobrze rozkłada się na blok. Histogram jednego okna mieści się w pamięci współdzielonej bloku. |
| Histogram 256 liczników unsigned int w pamięci współdzielonej, zliczany atomicAdd | Wiele wątków bloku dopisuje bajty do tego samego histogramu, więc potrzebne są operacje atomowe. W pamięci współdzielonej są dużo tańsze niż w globalnej. |
| Entropia w double: każdy wątek liczy składniki swoich koszyków, potem redukcja drzewiasta w bloku | Zgodnie z propozycją z README. Kolejność dodawania różni się od wersji referencyjnej, więc wynik może różnić się na ostatnich bitach (rozdział 5.3). |
| Plik czytany do pamięci przypiętej (cudaMallocHost) i kopiowany na GPU raz; z GPU wraca tylko tablica entropii | Kopiowanie z pamięci przypiętej jest szybsze, a ilość przesyłanych danych najmniejsza z możliwych. |
| Tryb przyrostowy: tyle bloków, ile GPU uruchamia naraz (cudaOccupancyMaxActiveBlocksPerMultiprocessor × liczba multiprocesorów), każdy z ciągłym zakresem okien | Każdy zakres zaczyna się od histogramu liczonego od zera, więc zakresów nie powinno być więcej, niż trzeba do zajęcia całego GPU. |
| Kontekst CUDA tworzony przed pomiarem czasu (cudaFree(0)) | To jednorazowy koszt startu programu, niezależny od pliku. |
| Parametr "_--block_" (potęga 2, 32–1024, domyślnie 256) | Redukcja drzewiasta wymaga potęgi 2. Wpływ rozmiaru bloku mierzymy w rozdziale 7.3. |

Działanie programu:
`flowchart TD
    A["parse_args + --block<br/>cudaFree(0): kontekst CUDA"] --> B["odczyt pliku do pamięci przypiętej"]
    B --> C["cudaMemcpy na GPU (transfer_na_gpu)"]
    C --> D{"--mode"}
    D -->|full| E1["full_kernel: blok = okno<br/>atomicAdd w pamięci współdzielonej<br/>redukcja entropii w bloku"]
    D -->|incremental| E2["incremental_kernel: blok = ciągły zakres okien<br/>atomicSub / atomicAdd dla S bajtów"]
    E1 --> F["full_kernel dla okna niepełnego (1 blok)"]
    E2 --> F
    F --> G["cudaMemcpy tablicy entropii (transfer_z_gpu)<br/>cudaEventSynchronize"]
    G --> H["detect_changes, write_results, write_times (CPU)"]`

Wpływ zawartości pliku na operacje atomowe: w pliku losowym wątki bloku trafiają w różne liczniki, więc atomicAdd rzadko na siebie czekają. W pliku wzorzec16.bin kolejne wątki trafiają w 16 liczników, a w stale.bin wszystkie wątki zwiększają ten sam licznik, więc operacje atomowe wykonują się po kolei. Ten wpływ mierzymy w rozdziale 7.3.

W pliku czasy.csv dochodzą etapy "transfer_na_gpu" i "transfer_z_gpu", mierzone zdarzeniami CUDA (cudaEvent). Etap "obliczenia" obejmuje tylko kernele. Przed odczytem czasów program czeka na zakończenie pracy GPU (cudaEventSynchronize).

# 5. Testy poprawności

Przed pomiarami czasu każda wersja musi dać ten sam wynik co wersja referencyjna.

## 5.1 Pliki testowe

Generator zapisuje użyte ziarno losowania, aby pliki dało się odtworzyć.

| Plik            | Zawartość                            | Oczekiwany wynik                      |
| --------------- | ------------------------------------ | ------------------------------------- |
| stale.bin       | same zera                            | H = 0                                 |
| wzorzec16.bin   | bajty 0–15 powtarzane po kolei       | H = 4                                 |
| losowy.bin      | losowe bajty                         | H blisko 8                            |
| segmenty.bin    | sklejone: tekst, zera, losowe bajty  | zmiany w znanych miejscach            |
| pusty.bin       | 0 bajtów                             | brak okien                            |
| nierowny.bin    | 66 536 losowych bajtów               | ostatnie okno niepełne                |
| lorem_ipsum.txt | tekst lorem ipsum zakodowany w UTF-8 | taki sam dla wszystkich implementacji |
| only_text.pdf   | realny dokument pdf                  | taki sam dla wszystkich implementacji |

## 5.2 Sposób porównania

Porównanie wykonuje skrypt tools/check.py. Wzorcem jest wersja referencyjna w trybie full. Każdy plik z 5.1 sprawdzamy dla par (W, S): (4096, 4096), (4096, 1024), (1000, 300), (65536, 65536) – jedno pełne okno – i (100000, 100000) – plik krótszy od okna. Każdą wersję uruchamiamy w trybach full i incremental: OpenMP dla 1, 2, 3 i 8 wątków, MPI dla 1, 3 i 8 procesów w obu trybach "--dist" (8 procesów to więcej procesów niż okien), CUDA dla bloków 32, 256 i 1024.

- Entropia porównywana okno po oknie, z tolerancją 1e-9; numery okien, początki, długości i znaczniki niepełnych okien muszą być identyczne.
- Listy zmian muszą być takie same.
- Tryb przyrostowy musi dać ten sam wynik co liczenie od zera.
- Okna na granicach fragmentów MPI liczone dokładnie raz (liczba okien i ich pozycje zgodne z referencją).
- Wartości oczekiwane: H = 0 dla stale.bin, H = 4 dla wzorzec16.bin (gdy W jest wielokrotnością 16), H > 7,9 dla losowy.bin przy W ≥ 4096.
- Kody wyjścia: 1 dla błędnych parametrów, 2 dla brakującego pliku.

## 5.3 Wyniki testów i różnice między wersjami

Wynik tools/check.py (surowe wyniki: results/testy/podsumowanie.csv). Każde uruchomienie to jeden plik, jedna para (W, S), jeden tryb i jedna konfiguracja wersji. Wszystkie wersje przeszły wszystkie testy, łącznie z wartościami oczekiwanymi i kodami wyjścia.

| Wersja | Uruchomienia | Wynik testów | Największe \|ΔH\| względem referencji | Różnice względem referencji |
| ------ | ------------ | ------------ | ------------------------------------ | --------------------------- |
| Referencyjna – tryb przyrostowy | 40 | OK | 0 | brak, wynik identyczny bit w bit |
| OpenMP (1, 2, 3, 8 wątków), oba tryby | 320 | OK | 0 | brak, te same funkcje co referencja |
| MPI (1, 3, 8 procesów, --dist read i send), oba tryby | 480 | OK | 0 | brak, te same funkcje co referencja |
| CUDA (bloki 32, 256, 1024), oba tryby | 240 | OK | 1·10⁻¹² | inna kolejność sumowania (redukcja drzewiasta) i log2 z biblioteki CUDA |

Różnica w wersji CUDA jest na ostatniej z 12 cyfr po przecinku zapisanych w entropia.csv, czyli dużo poniżej tolerancji 1e-9. Listy zmian (zmiany.csv) są identyczne we wszystkich wersjach. Testy z 8 procesami MPI obejmują przypadki, w których procesów jest więcej niż okien (W = 65 536 i W = 100 000 dla plików 64 KiB), więc część procesów nie dostaje żadnego okna.

# 6. Metodyka pomiarów

## 6.1 Sprzęt i oprogramowanie

Wszystkie pomiary wykonano na jednym komputerze (1 węzeł). Pełny opis środowiska (lscpu, free, nvidia-smi, wersje narzędzi) zapisuje tools/bench.py w results/system.txt.

| Element                                  | Wartość                           |
| ---------------------------------------- | --------------------------------- |
| Procesor (model, rdzenie, wątki)         | Intel Core i5-8400, 2,8 GHz, 6 rdzeni, 6 wątków |
| Pamięć RAM                               | 16 GB, z czego 7,7 GiB dostępne dla WSL2 |
| Karta graficzna                          | NVIDIA GeForce GTX 1080, 8 GB, Pascal (sm_61), sterownik 560.94 |
| System operacyjny                        | Windows 11 Home, Ubuntu 22.04.5 LTS w WSL2 (jądro 6.18.58.1-microsoft-standard-WSL2) |
| Kompilatory i wersje                     | g++ 11.4.0, nvcc 12.6.85 |
| Biblioteka MPI, CUDA – wersje            | Open MPI 4.1.2, CUDA Toolkit 12.6 |
| Skrypty                                  | Python 3.10.12, matplotlib 3.5.1 |

## 6.2 Sposób pomiaru

- Osobno czas obliczeń (histogramy i entropia) i czas całości (z odczytem pliku, transferami, komunikacją i zapisem).
- Jedno uruchomienie na rozgrzewkę, potem 7 pomiarów; podajemy medianę i rozrzut (min–max). Pomiarów jest więcej niż wymagane minimum 5, bo w WSL2 pojedyncze uruchomienia potrafiły trwać kilka razy dłużej niż typowe.
- Na GPU czasy etapów mierzą zdarzenia CUDA, a przed ich odczytem program czeka na koniec pracy GPU (cudaEventSynchronize).
- W MPI etapy mierzy MPI_Wtime na procesie 0 między barierami, więc czas etapu obejmuje najwolniejszy proces.
- Pliki wejściowe leżą na dysku Linuksa w WSL2 (nie w /mnt/c). Rozgrzewka wczytuje plik do pamięci podręcznej systemu, więc etap "odczyt" mierzy głównie kopiowanie z pamięci podręcznej, a nie odczyt z dysku.
- Pomiary wykonuje tools/bench.py; surowe czasy etapów każdego uruchomienia są w results/pomiary.csv, a mediany i rozrzut w results/tabele/mediany.csv. Wykresy i tabele tworzy tools/plots.py.

## 6.3 Plan eksperymentów

| Eksperyment | Co zmieniamy | Wartości |
| ----------- | ------------ | -------- |
| skalowanie | liczba wątków OpenMP lub procesów MPI (oba tryby --dist) | 1, 2, 4, 6 (procesor ma 6 rdzeni) |
| skalowanie | rozmiar pliku losowego | 100 MiB, 500 MiB, 1 GiB |
| gpu | rozmiar bloku GPU | 32, 64, 128, 256, 512, 1024 |
| gpu | zawartość pliku | same zera (stale), 16 wartości (wzorzec16), losowe bajty; każdy w rozmiarach jak wyżej |
| przyrostowy | krok przy oknie 4096 B, tryb full i incremental, plik 100 MiB | 4096, 1024, 256, 64 |
| dokładność | okno i krok dla segmenty.bin, próg 1,0 | (4096, 4096), (4096, 1024), (1024, 1024), (1024, 256), (256, 64) |

Domyślnie W = S = 4096 B, próg 1,0, tryb full. Wersje równoległe w eksperymencie przyrostowym: OpenMP 6 wątków, MPI 6 procesów (--dist read), CUDA blok 256.

## 6.4 Miary

Przyspieszenie i efektywność dla OpenMP i MPI, przy tym samym pliku i tej samej metodzie:

S(p) = \\frac{T(1)}{T(p)}, \\qquad E(p) = \\frac{S(p)}{p}

T(1) to czas tej samej wersji uruchomionej z 1 wątkiem lub 1 procesem.

- Przepustowość w GiB/s: rozmiar pliku podzielony przez czas obliczeń albo czas całości.
- Udział transferów i komunikacji w czasie całości.
- Błąd entropii: największa różnica względem wartości oczekiwanej z tabeli generatora.
- Dokładność wskazania znanych granic w segmenty.bin: odległość w bajtach do najbliższej wykrytej zmiany, granice pominięte (żadnej zmiany bliżej niż W) i fałszywe zmiany (dalej niż W od każdej granicy).

Uwagi z wymagań: liczby wątków GPU nie używamy we wzorze na efektywność; przyspieszenie GPU podajemy z nazwą wersji odniesienia (wersja referencyjna); wynik MPI z jednego komputera oznaczamy jako lokalny.

# 7. Wyniki

Wszystkie liczby to mediany z 7 pomiarów. Tabele z rozrzutem są w results/tabele, a wykresy w results/wykresy.

## 7.1 Przykładowy wynik programu

![Entropia segmenty.bin](../results/wykresy/entropia_segmenty.png)

Wykres pokazuje entropię kolejnych okien pliku segmenty.bin (tekst, zera, losowe bajty, tekst) z prawdziwymi granicami (linie przerywane) i wykrytymi zmianami. Dokładność lokalizacji granic 10 000, 25 000 i 45 000 (results/tabele/dokladnosc.csv):

| W | S | Wykryte zmiany | Pominięte granice | Fałszywe zmiany | Odległość od granic 10 000 / 25 000 / 45 000 [B] |
| - | - | -------------- | ----------------- | --------------- | ------------------------------------------------ |
| 4096 | 4096 | 4 | 0 | 0 | 1808 / 424 / 56 |
| 4096 | 1024 | 8 | 0 | 0 | 240 / 424 / 56 |
| 1024 | 1024 | 4 | 0 | 0 | 240 / 424 / 56 |
| 1024 | 256 | 7 | 0 | 0 | 16 / 168 / 56 |
| 256 | 64 | 5 | 1 | 0 | 16 / 40 / pominięta |

Przy ustawieniach domyślnych program znajduje wszystkie trzy granice, a największa odległość (1808 B) jest mniejsza od długości okna. Granica 10 000 daje dwie zmiany (8192 i 12 288), bo okno 8192–12 287 zawiera częściowo tekst (1808 B), a częściowo zera (2288 B) i jego entropia leży między nimi. Mniejszy krok poprawia dokładność do 16–168 B, ale przy nachodzących oknach jedna granica daje kilka zmian w sąsiednich pozycjach. Przy W = 256 i S = 64 granica losowe→tekst zostaje pominięta: entropia spada stopniowo przez 4 okna, a każdy pojedynczy skok jest mniejszy od progu 1,0 (zgodnie z uwagą z 3.3).

Błąd entropii względem wartości oczekiwanych z tabeli generatora: stale.bin – 0 we wszystkich wersjach, wzorzec16.bin – 0 (H = 4 dokładnie do 12 cyfr), losowy.bin – entropia okien 4096 B od 7,947 do 7,962. Odchylenie od 8 nie jest błędem programu, tylko skutkiem skończonej próbki: 4096 losowych bajtów nie rozkłada się idealnie równo na 256 wartości.

## 7.2 OpenMP i MPI

![Czas OpenMP i MPI](../results/wykresy/skalowanie_czas.png)

![Przyspieszenie OpenMP i MPI](../results/wykresy/skalowanie_przyspieszenie.png)

![Efektywność OpenMP i MPI](../results/wykresy/skalowanie_efektywnosc.png)

Wyniki dla pliku 1 GiB (pomiary MPI lokalne, 1 węzeł):

| Wersja | p | Obliczenia [s] | S(p) obliczeń | E(p) obliczeń | Całość [s] | S(p) całości | Komunikacja / całość |
| ------ | - | -------------- | ------------- | ------------- | ---------- | ------------ | -------------------- |
| OpenMP | 1 | 1,437 | 1,00 | 1,00 | 2,281 | 1,00 | – |
| OpenMP | 6 | 0,306 | 4,70 | 0,78 | 1,187 | 1,92 | – |
| MPI, każdy czyta sam | 1 | 1,449 | 1,00 | 1,00 | 2,273 | 1,00 | 0,1% |
| MPI, każdy czyta sam | 6 | 0,331 | 4,37 | 0,73 | 0,738 | 3,08 | 0,2% |
| MPI, proces 0 rozsyła | 1 | 1,460 | 1,00 | 1,00 | 3,508 | 1,00 | 4,9% |
| MPI, proces 0 rozsyła | 6 | 0,324 | 4,51 | 0,75 | 1,824 | 1,92 | 15,3% |

Same obliczenia skalują się prawie liniowo do 4 wątków lub procesów (E(4) = 0,94–1,0 dla 1 GiB) i nieco gorzej przy 6 (E(6) ≈ 0,73–0,78), kiedy zajęte są wszystkie rdzenie procesora, a obok działa jeszcze system i WSL2. Dla 100 MiB obliczenia trwają kilkadziesiąt milisekund i rozrzut pomiarów jest porównywalny z zyskiem, więc przyspieszenie jest mniej regularne.

Czas całości skaluje się dużo słabiej. W OpenMP odczyt pliku (0,74 s dla 1 GiB) jest sekwencyjny i przy 6 wątkach stanowi ponad 60% czasu całości. MPI z odczytem przez każdy proces osobno zrównolegla także odczyt (0,27 s przy 6 procesach), dlatego ma najlepszy czas całości (S = 3,08). MPI z rozsyłaniem przez proces 0 płaci za odczyt całego pliku przez jeden proces (1,05 s) i przesłanie fragmentów (0,27 s), więc komunikacja to 15% czasu całości i wersja jest wolniejsza od OpenMP. Zebranie wyników (MPI_Gatherv, 2 MiB entropii) trwa ok. 1–4 ms.

## 7.3 CUDA

![Przepustowość GPU](../results/wykresy/gpu_przepustowosc.png)

![Etapy GPU](../results/wykresy/gpu_etapy.png)

Plik losowy 1 GiB, blok 256: odczyt 0,646 s, transfer na GPU 0,091 s (10,9 GiB/s), obliczenia 0,032 s (30,8 GiB/s), transfer z GPU 0,0006 s, całość 1,177 s. Same obliczenia są 44 razy szybsze niż w wersji referencyjnej (1,42 s), ale całość tylko ok. 2 razy, bo dominuje odczyt pliku. Transfer na GPU trwa prawie 3 razy dłużej niż obliczenia, więc nawet z danymi już w pamięci liczenie na GPU opłaca się tylko wtedy, gdy plik trafia na kartę raz. Pozostała część czasu całości (ok. 0,4 s dla 1 GiB) to głównie alokacja i zwalnianie 1 GiB pamięci przypiętej i pamięci GPU oraz zapis CSV.

Rozmiar bloku: najlepsze są bloki 64–128 wątków (36–37 GiB/s dla pliku losowego 1 GiB). Przy oknie 4096 B blok 1024 wątków ma tylko 4 bajty na wątek, więc koszt zerowania histogramu, barier i redukcji przeważa, a na multiprocesorze mieszczą się tylko 2 takie bloki. Dla 100 MiB przepustowość jest niższa (12–19 GiB/s), bo stały koszt uruchomienia kernela i niepełne wykorzystanie GPU mają większy udział.

Wpływ zawartości pliku na operacje atomowe (1 GiB): stale.bin, gdzie wszystkie wątki zwiększają ten sam licznik, jest najwolniejszy (16–29 GiB/s, zależnie od bloku), ale tylko o 2–21% wolniejszy od pliku losowego (19–37 GiB/s). Najszybszy jest wzorzec16.bin (24–69 GiB/s). Prawdopodobnie przy 16 licznikach każdy leży w innym banku pamięci współdzielonej, a w pliku losowym wątki warpu trafiają w różne liczniki tego samego banku i czekają na siebie (konflikty banków). Konkurencja o jeden licznik okazała się na tym GPU mniej kosztowna, niż zakładał opis tematu.

## 7.4 Tryb przyrostowy

![Tryb przyrostowy](../results/wykresy/przyrostowy.png)

Plik losowy 100 MiB, W = 4096 B, zysk = czas obliczeń full / czas obliczeń incremental (results/tabele/przyrostowy.csv):

| Wersja | S = 4096 | S = 1024 | S = 256 | S = 64 |
| ------ | -------- | -------- | ------- | ------ |
| Referencyjna | 0,72 | 1,30 | 1,61 | 1,73 |
| OpenMP, 6 wątków | 0,71 | 1,29 | 1,41 | 2,29 |
| MPI, 6 procesów | 0,65 | 1,43 | 1,13 | 1,87 |
| CUDA, blok 256 | 0,93 | 1,13 | 1,17 | 1,15 |

Przy S = W tryb przyrostowy jest wolniejszy (zysk 0,65–0,93), bo dla każdego okna odejmuje S bajtów i dodaje S bajtów, czyli dotyka dwa razy więcej bajtów niż liczenie od zera. Przy S = 1024 i mniejszym tryb przyrostowy jest szybszy, ale zysk (1,3–2,3) jest dużo mniejszy niż stosunek W/(2S) (2 dla S = 1024, 32 dla S = 64). Przy małym kroku koszt histogramu spada, a koszt entropii zostaje: każde okno to nadal 256 koszyków i log2 dla każdego niezerowego. Na GPU zysk jest mały (ok. 1,15), bo tryb przyrostowy liczy okna zakresu po kolei i ma tylko 2S bajtów pracy na blok na okno, a redukcja entropii z barierami kosztuje tyle samo.

## 7.5 Zestawienie wersji

Najlepszy czas całości każdej wersji dla pliku losowego 1 GiB, W = S = 4096 B, tryb full (results/tabele/zestawienie.csv). Wszystkie wersje mierzą ten sam zakres operacji: od odczytu pliku do zapisu CSV.

| Wersja          | Konfiguracja       | Czas obliczeń [s] | Czas całości [s] | GiB/s (obliczenia) | GiB/s (całość) | Przyspieszenie obliczeń / całości względem wersji referencyjnej |
| --------------- | ------------------ | ----------------- | ---------------- | ------------------ | -------------- | ---------------------------------------------------------------- |
| Referencyjna    | 1 wątek            | 1,422 | 2,305 | 0,70 | 0,43 | 1,0 / 1,0 |
| OpenMP          | 6 wątków           | 0,306 | 1,187 | 3,27 | 0,84 | 4,6 / 1,9 |
| MPI (każdy czyta sam) | 6 procesów, 1 węzeł (lokalnie) | 0,331 | 0,738 | 3,02 | 1,35 | 4,3 / 3,1 |
| MPI (proces 0 rozsyła) | 4 procesy, 1 węzeł (lokalnie) | 0,362 | 1,652 | 2,76 | 0,61 | 3,9 / 1,4 |
| CUDA            | blok 512           | 0,038 | 1,159 | 26,2 | 0,86 | 37,3 / 2,0 |

Konfigurację wybrano według najkrótszego czasu całości, dlatego dla CUDA jest to blok 512, choć najszybsze obliczenia daje blok 64–128 (7.3); różnice czasu całości między blokami mieszczą się w rozrzucie odczytu pliku.

# 8. Wnioski i podsumowanie

**1. Czy wszystkie wersje dają ten sam wynik co wersja referencyjna?** Tak. OpenMP i MPI dają wynik identyczny bit w bit, bo używają tych samych funkcji z common/entropy_common.hpp i tej samej kolejności sumowania. CUDA różni się najwyżej o 1·10⁻¹², co wynika z innej kolejności sumowania i innej implementacji log2. Listy zmian są we wszystkich wersjach identyczne. Tryb przyrostowy daje dokładnie ten sam wynik co liczenie od zera, bo histogram zawiera liczby całkowite (rozdział 5.3).

**2. Ile przyspieszają wersje równoległe, gdy doliczymy odczyt pliku, przesyłanie danych i komunikację?** Dużo mniej niż same obliczenia. Dla 1 GiB obliczenia przyspieszają 4,3–4,7 razy na 6 rdzeniach (OpenMP i MPI) i 44 razy na GPU, a całość tylko 1,9–3,1 razy. Powodem jest odczyt pliku (0,7–0,8 s, około jednej trzeciej czasu wersji referencyjnej), który w wersji referencyjnej, OpenMP i CUDA jest sekwencyjny. Zgodnie z prawem Amdahla ogranicza to przyspieszenie całości do około 3. Najlepszy czas całości ma MPI, w którym każdy proces czyta swój fragment sam, bo zrównolegla także odczyt. Rozsyłanie danych przez proces 0 jest najgorszym wariantem: jeden proces czyta cały plik, a potem wysyła 1 GiB do pozostałych. Na GPU transfer na kartę (0,09 s) trwa dłużej niż same obliczenia (0,03 s). Wszystkie wyniki MPI są lokalne (1 węzeł) i nie mówią nic o skalowaniu na klastrze.

**3. Czy zmiany entropii pokazują granice segmentów doklejonych do pliku i jak dokładnie?** Tak. Przy domyślnych ustawieniach (W = S = 4096 B, próg 1,0) program znajduje wszystkie 3 granice w segmenty.bin bez fałszywych zmian, z błędem najwyżej 1808 B, czyli mniejszym od długości okna. Mniejszy krok poprawia dokładność do kilkudziesięciu bajtów, ale jedna granica daje wtedy kilka sąsiednich zmian. Zbyt małe okno i krok przy stałym progu mogą granicę pominąć, bo entropia zmienia się stopniowo w kilku małych skokach (W = 256, S = 64).

**Kiedy opłaca się tryb przyrostowy.** Tylko gdy krok jest wyraźnie mniejszy od okna. Przy S = W tryb przyrostowy jest o 7–35% wolniejszy, przy S = W/4 i mniejszym szybszy o 12–130%. Zysk jest ograniczony, bo przy małym kroku przeważa koszt liczenia entropii z 256 koszyków dla każdego okna. Na GPU zysk jest najmniejszy (ok. 15%).

**Ograniczenia projektu.**

- Pomiary na jednym komputerze z 6 rdzeniami bez hyper-threadingu; MPI tylko lokalnie.
- WSL2 to maszyna wirtualna z 7,7 GiB pamięci. Pomiary mają duży rozrzut, a największe pliki (1 GiB) mogą wypaść z pamięci podręcznej. Raz wymusiło to powtórzenie pomiarów GPU dla 1 GiB.
- Odczyt pliku mierzymy z pamięci podręcznej systemu (po rozgrzewce), nie z zimnego dysku.
- Cały plik musi zmieścić się w pamięci RAM (i w pamięci GPU w wersji CUDA).
- Pliki testowe do pomiarów są syntetyczne; wyniki zależności od zawartości dotyczą tylko trzech skrajnych przypadków.
