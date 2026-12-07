# Montagem do Ato 1

`render_ato1.py` gera `Ato1_montagem_SEM_SOM.mp4` — 48,4 s, 1920×1080, 30 fps, sem som,
alinhado com `lazyj-tsuki-dialogo-completo-duas-vozes.wav`.

## Como correr

1. `split_poses.py` — corta as folhas `lazyj-cinco-poses.png` e `tsuki-cinco-poses.png`
   (no Drive, em `video/conteúdos`) em cinco poses cada, com fundo transparente.
2. `render_ato1.py` — lê `timeline_ato1.json` e o WAV, e escreve o vídeo.

Precisa de Python com PIL e numpy, e de ffmpeg no PATH.

## timeline_ato1.json

`segments` diz quem fala em cada intervalo; `falas` tem o texto com o tempo de entrada.
Os tempos vieram da transcrição do áudio mais a medição dos blocos de fala no WAV.
Para mudar o alinhamento, editar este ficheiro e voltar a correr o render.

## Por fazer

- Substituir as cinco fichas por fotos reais.
- Sobrepor o áudio.
- Regravar a última fala: a voz diz «Psuki» em vez de «Tsuki».
- As duas vozes estão quase no mesmo tom (100–119 Hz). Afastá-las com pitch e formantes.
- Abrir pausas de 1 a 1,5 s depois dos remates, senão o riso da sala tapa a fala seguinte.

`analise_vozes.py` foi o que mediu os blocos de fala e tentou separar as vozes por timbre.
A separação automática falhou (deu a maior parte da narração à Tsuki); o alinhamento bom
veio da transcrição. Fica aqui porque a medição dos blocos e da envolvente continua a servir.
