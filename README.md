# Gemini Flashcards para Anki

Add-on local que abre uma conversa com a Gemini API e transforma respostas em
cartões Basic editáveis antes de gravá-los no Anki.

## Instalação para desenvolvimento

Copie a pasta `gemini_flashcards_addon` para a pasta `addons21` do seu perfil
do Anki e reinicie o Anki. No menu **Ferramentas**, abra **Gemini Flashcards**
e escolha **Configurar chave**.

Crie uma chave em [Google AI Studio](https://aistudio.google.com/app/apikey).
Ela nunca é incluída no add-on ou neste repositório. O Anki salva a chave na
configuração local do seu perfil; não compartilhe esse arquivo de configuração.

No mesmo diálogo, use **Instruções permanentes** para definir regras que devem
ser aplicadas em todas as conversas: idioma, perfil da prova, estrutura das
questões, tom e quantidade exata de cartões. Essas instruções ficam locais no
perfil e acompanham cada pedido enviado ao Gemini.

## Uso

1. Escolha o baralho, um tipo de nota com ao menos dois campos e a quantidade
   exata de cartões no seletor **Cartões**.
2. Descreva o conteúdo no chat, por exemplo: `Sobre mitose, com foco nas fases`.
3. Clique em **Extrair cartões da resposta**, revise os campos e selecione os
   cartões que deseja inserir.
4. Clique em **Inserir cartões selecionados**.

Use **Limpar cartões gerados** para esvaziar a prévia sem apagar notas já
inseridas na sua coleção.

O primeiro campo do tipo de nota recebe a frente, o segundo recebe o verso e
as tags retornadas são aplicadas à nota. O add-on inclui a quantidade escolhida
explicitamente no pedido enviado ao Gemini.
