# Bronnencontrole HomeGlow

Elke nacht om middernacht haalt deze taak de bronnen van de demo live op (ACM, SVP, RVO, gemeente Purmerend, Milieu Centraal,
CBS en andere) en bewaart een verslag met datum en tijd in `laatste.md` en `uitkomst-[datum].md`.
Bij zes sleutelpagina's staat ook een verwachte tekst of getal in `links.csv`; staat dat er niet meer, dan krijgt de pagina de status AFWIJKING.
Een link die geen 200 geeft of een afwijking leidt tot een mail van GitHub.
Uitzondering: een 403 (de site weigert de computers van GitHub) mailt pas als hij drie nachten op rij voorkomt.
Hij staat wel meteen onder Aandacht in het verslag.

Dit is een controle van de bronnen. Het is geen onderdeel van het HomeGlow-product.
