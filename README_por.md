<!-- =============================================================================
URTC-COMMON
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/URTC_COMMON_BANNER.svg" alt="URTC-COMMON banner" width="100%">
</p>

# 🧩 URTC-COMMON

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | 🇵🇹 <b>Português</b></p>

### O protocolo CAN como dados: especificação, codecs gerados, vetores de conformidade e transportes partilhados

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Format-JSON%20%2B%20Python-083fa1.svg" alt="Format">
  <img src="https://img.shields.io/badge/Languages-8-00E5FF.svg" alt="Languages">
  <img src="https://img.shields.io/badge/Version-0.4.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Tests-3913-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

**Ponto de honestidade: o que funciona mesmo hoje:** este repositório contém uma especificação, geradores, vetores de teste e uma pequena biblioteca Python. Tudo é executado e testado em CI, e URTC, URTC-FLASHER, URTC-TESTER, URTC-UPDATER, URTC-WEB-STUDIO, URTC-GATEWAY, URTC-SMART-RACK e URTC-VISION-TOOL levam cópias de partes dela, vigiadas por um ficheiro de bloqueio; o que um repositório não vai buscar aqui continua a escrever à mão. Os testes que comparam a especificação com essas cópias leem o seu texto quando os repositórios estão clonados ao lado deste, e são ignorados quando não estão. Nada disto foi executado contra uma placa ou um adaptador CAN: os transportes são testados com simulações, e a especificação indica para cada identificador quais as implementações que o definem, de modo que as lacunas ficam visíveis em vez de se darem por resolvidas.

---

> **Estado de segurança (safety e security):** este ecossistema não é um sistema de segurança certificado e a placa da cabeça só foi experimentada em bancada, não em uso diário. O bootloader principal verifica as imagens de firmware com CRC32 e um registo Ed25519 face a uma tabela de chaves públicas e não guarda nenhum segredo; as versões oficiais são assinadas com a chave de assinatura de imagens das versões, enquanto as compilações de bancada confiam numa chave pública de desenvolvimento (`signing_key_kind: dev`), pelo que qualquer pessoa pode produzir uma imagem que um bootloader de bancada aceita; a paragem por CAN, várias cabeças num barramento e o suporte de ferramentas não foram experimentados em placas. Leia a [base de segurança](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e o [modelo de ameaças](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de confiar em qualquer afirmação deste repositório sobre a segurança de uma pessoa.

## 📋 Num relance

| | |
|---|---|
| Versão | `0.4.0` |
| Maturidade | Funcional |
| Testes | 3913 |
| Tecnologia | JSON / Python |
| Em hardware real | Só simulado: testado com emuladores, dublês de teste ou simuladores; não há registo de execução em hardware real para esta versão |

**Ir para:** [Visão geral](#-visão-geral) · [Arquitetura](#-arquitetura) · [Início rápido](#-início-rápido) · [Testes](#-testes) · [Estrutura](#-estrutura-do-repositório) · [Relacionados](#-projetos-relacionados)

<!-- urtc-section:status_common -->
## 🚦 Estado do projeto

🟢 feito e verificado · 🟡 funciona, com limites conhecidos · 🟠 a meio ou por verificar · 🔴 por fazer ou a não funcionar. Nada é verde se nunca correu em hardware real.

| Parte | Estado | O que o repositório consegue demonstrar |
| --- | :---: | --- |
| Software | 🟡 | Código partilhado pelos outros programas; verificado só com testes num PC. |
| Testes | 🟢 | A bateria de testes passa na CI em cada envio. |
| Segurança | 🟡 | As versões são assinadas com Ed25519 e verificadas antes de usar; o tratamento das chaves não foi revisto por mais ninguém. |
| Interface e protocolos | 🟡 | As rotas ou mensagens que oferece estão documentadas e testadas com um cliente; ainda nem todos os clientes as usaram |
| Distribuição | 🟠 | Publicado como release; instalá-lo numa máquina limpa está documentado mas não registado |
| Documentação | 🟡 | README em oito línguas e documentos de referência; as traduções não foram revistas por falantes nativos. |

<!-- /urtc-section:status_common -->

## 🎯 Visão geral

O protocolo CAN da cabeça de ferramenta, escrito uma só vez como dados, e tudo o que dele decorre:

* [Especificação](spec/can_protocol.json): cada identificador com a sua direção, regra de comprimento, estrutura, ferramentas e bloqueios, as cargas mágicas, os registos do escravo e o subconjunto SLCAN, e quais as implementações que definem cada um.
* [Contratos](docs/CONTRACTS.md): o que uma implementação deve fazer, quem implementa o quê hoje, e as lacunas e diferenças conhecidas.
* [Formato da especificação](docs/SPEC_FORMAT.md): as chaves do ficheiro e como acrescentar ou alterar um identificador.
* [Migração](docs/MIGRATION.md): a ordem pela qual cada repositório a pode adotar e como uma verificação mantém as cópias iguais.
* [Tabela do protocolo](docs/PROTOCOL_TABLE.md): todos os identificadores numa tabela, gerada a partir da especificação.
* [Várias cabeças de ferramenta num barramento](docs/MULTINODE.md): endereçamento, descoberta e regras de segurança; implementados no firmware URTC atrás de um interruptor desligado por predefinição, testados apenas no computador e não testados em hardware.
* Auxiliares de interface: `src/urtc_ui`: a lista de idiomas, os indicadores de estado e a formatação de identificadores, débitos e tramas que os programas de ambiente de trabalho podem partilhar (sem Qt; o URTC-FLASHER e o URTC-TESTER trazem uma cópia feita com `vendor_copy.py --set ui`).
* Peças de firmware: `firmware_base/urtc_crc8.h`, o CRC-8 das tramas série do rack e da visão num só sítio (copiado com `vendor_copy.py --set firmware_base`), e `generated/urtc_fw_vectors.h`, os vetores que o próprio firmware tem de passar (campos de versão, cargas mágicas, valores de verificação do CRC-8) como tabelas C (`--set fw_vectors`).
* A camada de trama e o limitador de frequência das ligações série: `firmware_base/urtc_frame.h` (byte inicial, versão, comprimento, completude e CRC-8 de uma trama cujo byte de comprimento está numa posição dada, e o caminho inverso) e `firmware_base/urtc_rate_limiter.h` (o intervalo mínimo entre mensagens aceites, através do retorno a zero do contador de milissegundos), com uma referência em Python (`frame_layer.py`), vetores do limitador e um teste em C que sujeita ambos os cabeçalhos a cada vetor de análise do rack e do sensor de visão (copiados com `vendor_copy.py --set firmware_frame`)
* Um glossário das expressões que vários programas dizem: `spec/i18n/glossary.json` nomeia cada uma uma só vez, nos oito idiomas, e lista as chaves do flasher, do tester, do Web Studio e do updater que a têm de dizer assim (Fechar, Atualizar, Limpar, PID do aquecedor, Pesquisa de portas ...); `tools/i18n_glossary.py` verifica o ficheiro, verifica os programas ao lado deste repositório (maiúsculas, acentos e pontuação são ignorados, uma palavra diferente não) e reescreve as linhas dos ficheiros `.lng` e `.json` que diferem; a comparação noturna executa-o
* Uma só fonte para os ficheiros de idioma: `spec/i18n/catalog/<programa>.json` guarda todos os textos do flasher, do tester, do Web Studio e do updater nos oito idiomas (um texto que o glossário nomeia é uma referência a ele); `tools/i18n_generate.py sync` escreve os ficheiros `.lng`, `.json` e `.py` de cada programa com um ficheiro de bloqueio (`urtc_i18n.lock.json`) e um teste próprio, e `check` (também na comparação noturna) falha quando um ficheiro não é o que o catálogo gera.
* O guia rápido dentro dos programas e as secções de README que partilham: `help_text.py` (passos curtos para cada um de flasher, tester e updater nos oito idiomas), `help_qt.py` e `qml/HelpDialog.qml` (a janela de ajuda; copiados com `--set help` e `--set help_qml`), e `spec/readme/sections.json` com `tools/readme_sections.py` (o Estado do projeto de cada programa e as partes que vários README partilham, escritas uma só vez nos oito idiomas e colocadas entre comentários marcadores no seu lugar da estrutura; `check` corre na comparação noturna)
* A asserção dos testes de host do firmware: `firmware_base/urtc_test.h` contém `TEST_ASSERT`, a macro que o firmware do rack, da ferramenta de visão e da cabeça definia três vezes; cada repositório copia-a com `vendor_copy.py --set firmware_test` e mantém o seu próprio `test_runner.h` com os seus conjuntos de testes.
* O cabeçalho de imagem: `firmware_base/urtc_image_header.h` (um cabeçalho de 32 bytes à frente de uma imagem de firmware com o hardware a que se destina, a versão em quatro componentes, o comprimento e o CRC-32, e a verificação de uma imagem inteira), a sua referência `src/urtc_common/image_header.py` e os vetores partilhados (`conformance/image_header_vectors.json`, `generated/image_header_vectors.h`); o cabeçalho também pode ficar dentro da imagem gravada, no deslocamento fixo `0x200` (`conformance/image_header_embedded_vectors.json`, `generated/image_header_embedded_vectors.h`), selado após a ligação por `tools/stamp_image.py seal` e lido por todas as ferramentas com uma única decisão e um interruptor de compatibilidade; a assinatura de uma versão é um registo separado (`docs/IMAGE_HEADER.md`).
* Identidade do bootloader e autenticação de imagens: `firmware_base/urtc_ed25519.h`, `urtc_auth.h` e `urtc_bl_select.h` (um verificador Ed25519, a decisão de instalar uma imagem assinada com contador anti-retrocesso e o endereçamento de um bootloader pelo número de série num barramento com várias cabeças), as suas referências em Python e os vetores partilhados; veja [docs/BOOTLOADER_AUTH.md](docs/BOOTLOADER_AUTH.md). O bootloader principal do firmware usa a verificação de imagens e a seleção pelo número de série.
* Rotação da chave de assinatura e estratégia de testes: `src/urtc_common/key_rotation.py` é a regra de referência para anunciar duas impressões digitais de chave em simultâneo (tramas `0x7ED`, estado em `0x7EB`) dentro de uma janela de rotação que é um parâmetro, ajustada a `conformance/key_rotation_vectors.json`; os testes de propriedades dos validadores e o método da execução local de mutação estão descritos em [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md). O lado do bootloader da janela está implementado no URTC mas desligado por omissão (`URTC_BL_ROTATION_COMMAND`), testado no anfitrião e nunca executado numa placa.
* [Vetores de conformidade](conformance/can_vectors.json): os bytes que toda a implementação deve reproduzir: cada estrutura, as recusas e os fluxos SLCAN.
* [Perfis de ferramenta](spec/tools.json): os 25 perfis de ferramenta (limites, watchdog, pinos, placa de expansão) e os controlos, as leituras e os comandos do painel de cada ferramenta como dados; o `generate_tools.py` escreve as tabelas de TypeScript e Python e [a tabela de ferramentas](docs/TOOLS_TABLE.md). Também aqui: o leitor da caixa negra com exportação para CSV e JSON (`blackbox.py`), o simulador do rack (`rack_sim.py`), tramas para testar uma placa com fuzzing, criadas a partir da especificação (`fuzz.py`) e a [tabela de compatibilidade](docs/COMPATIBILITY.md) de uma versão, criada a partir de `spec/versions.json`; e a [tabela de estado](docs/STATUS.md) do que já correu e do que ainda falta, criada a partir dos manifestos dos repositórios (`status_table.py`).
* [Configuração livre de uma cabeça](docs/FREE_TOOL.md): o que um rack faz com uma cabeça cujos jumpers de ID leem `0x1F`: pergunta (`0x1A3`), verifica a resposta e usa a identidade como a de uma cabeça lida por jumpers; até lá a cabeça fica no estado seguro. Modelado em `rack_sim.py`, com vetores partilhados (`conformance/rack_vectors.json`) que o firmware do rack reproduz.
* [Cenários do barramento simulado](docs/BUS_SCENARIOS.md): as falhas de um barramento CAN num ficheiro JSON (`urtc-scenario/1`): tramas perdidas, repetidas, reordenadas, atrasadas, perdidas em rajadas ou cortadas, um nó que se cala ou recusa uma ordem com o seu motivo, e uma cabeça em configuração livre que responde a `0x1A3` e `0x1A2` de maneiras diferentes. O `bus_scenario.py` verifica o ficheiro com rigor, aplica-o a qualquer transporte simulado e gera cenários de teste a partir de uma semente; a mesma semente dá as mesmas tramas. Desligado salvo se for pedido; o flasher e o tester executam os seus planos contra ele com `--scenario` e deixam um registo de evidência que diz que foi uma simulação.
* [Varrimentos dos simuladores](docs/FAULT_SWEEPS.md): o `fault_sweep.py` executa falhas de barramento com semente (tramas perdidas, repetidas, reordenadas, atrasadas, cortadas, um mestre calado) contra a regra com que uma cabeça segue a paragem e verifica que uma falha só a pode tornar mais segura, guardando a semente de todo o caso que quebre uma regra; o `sensitivity_sweep.py` varia as tolerâncias, a perda de calor e a posição do sensor do ferro simulado e indica o que sai dos seus limites, em Markdown, CSV ou JSON. Desligado salvo se for chamado, com os intervalos em ficheiros JSON; só simulação.
* **Placa virtual e ligações auxiliares:** `virtual_board.py` serve uma placa atrás de um adaptador SLCAN numa porta TCP (`python -m urtc_common.virtual_board`); escreva `socket://127.0.0.1:7777` onde uma ferramenta pede uma porta série e o flasher, o tester e o gateway funcionam de ponta a ponta sem hardware. Com `--firmware-repo DIR` (uma cópia do repositório URTC) compila a placa virtual do próprio firmware e liga-se a ela, dentro do WSL no Windows, de modo que os programas podem ser experimentados contra o verdadeiro caminho de receção do firmware. Com `--firmware-bootloader` liga-se em vez disso ao gémeo do bootloader (o verdadeiro C do bootloader da placa principal no anfitrião), de modo que uma atualização pode ser gravada através do código que a aceita ou recusa. `sensor_frame.py` é a referência da trama do sensor de visão; ela e a trama série do rack são a versão 2, big-endian como o barramento, com os seus vetores (`conformance/sensor_vectors.json`, `generated/sensor_vectors.h`).
* **Autoatualização a partir de um pacote assinado:** `self_update.py` é todo o fluxo de um programa que se atualiza sozinho a partir de uma release do GitHub, sem rede nem janela próprias (quem o chama passa a transferência e o progresso): oferece apenas uma versão estritamente superior com pacote para a plataforma, transfere só dos anfitriões de transferências de releases do GitHub, verifica o tamanho anunciado, o SHA-256 e a assinatura Ed25519 de `urtc-pkg/1|app|versão|plataforma|sha256|tamanho` com a chave fixada no programa, extrai sem nunca sair da pasta (sem `..`, caminho absoluto, ligação ou dispositivo), recusa instalar enquanto uma operação no barramento estiver a decorrer, mantém as duas últimas releases, volta atrás sozinha se o primeiro arranque falhar e regista cada passo. Só biblioteca padrão; copia-se com `vendor_copy.py --set update`.
* **O menu «Procurar atualizações» dos programas, pronto a desenhar:** `update_service.py` contém as opções (todas prudentes: nenhuma verificação sem pedido da pessoa, `auto_check` desligado, `require_confirmation` ligado, nenhuma opção para saltar a soma de verificação ou a assinatura nem para acrescentar um anfitrião; definições e variáveis `URTC_UPDATE_*`, o ambiente prevalece e `lowering_warnings` avisa quando uma execução baixa uma proteção), a chave Ed25519 das versões fixada com o seu identificador e os passos `check` / `prepare` / `install` / `rollback`; `update_controller.py` é a máquina de estados que uma janela desenha (a verificar, disponível, a transferir, pronto, a instalar, instalado, com progresso e erro codificado) e só instala depois de `confirm_install`; `launcher.py` arranca a versão para onde `current.txt` aponta e volta à anterior se um primeiro arranque falhar; `tools/make_update_package.py` constrói o `.zip` / `.tar.gz` reproduzível de uma versão com o seu `.sha256` e `.sig` e verifica-o com a chave fixada. Copiado com `vendor_copy.py --set update`.
* **Ferramentas:** `generate_constants.py` escreve o cabeçalho C, o módulo TypeScript, o módulo Python e a tabela (`--check` compara), `make_conformance.py` escreve os vetores (`--check`), `vendor_copy.py` copia partes para outro repositório com um ficheiro de bloqueio e verifica a cópia, e `ci_validate.py` é a verificação partilhada dos repositórios. O `make_glance.py` do URTC-DOCS escreve a tabela Num relance.
* **Pacote instalável:** cada release anexa um pacote wheel Python assinado (`urtc-common`, não está no PyPI), um arquivo de código-fonte assinado e o cabeçalho C gerado, também assinado, construídos de forma reprodutível por `make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); a assinatura é a das releases, em que os programas já confiam. Ver [o guia](docs/PACKAGE.md). `generate_canbus_doc.py` escreve as tabelas de referência de `docs/CANBUS.TXT` do repositório do firmware a partir da especificação (o texto à volta não é tocado, `--check` compara).

- **Registos de evidência e o seu histórico:** `evidence.py` escreve e verifica os registos (`urtc-evidence/1`, [docs/EVIDENCE.md](docs/EVIDENCE.md)); `evidence_history.py` lista os de uma pasta, do mais recente para o mais antigo, cada um verificado; `evidence_history_qt.py`, `qml/EvidenceHistoryDialog.qml` e `evidence_history_strings.py` (oito idiomas) são a janela Histórico que o URTC-FLASHER, o URTC-TESTER e o URTC-UPDATER partilham (copiada com `vendor_copy.py --set history_qt` e `--set history_qml`).

- **Notas de uma versão:** `tools/changelog_section.py VERSION [--heading] [--compat]` imprime a secção do CHANGELOG de uma versão e, com `--compat`, a tabela de compatibilidade de `docs/COMPATIBILITY.md` a seguir; os programas levam uma cópia (`vendor_copy.py --set release_notes`, com `--set compat` para a tabela) para que o corpo da sua versão tenha a mesma forma.

## 🧩 Papel no URTC

O URTC-COMMON é o lugar onde o protocolo CAN da cabeça de ferramenta é escrito uma só vez, como dados, para que o firmware, o URTC-FLASHER, o URTC-TESTER e o URTC-WEB-STUDIO deixem de manter quatro leituras distintas do mesmo texto. Contém a especificação, o que dela se gera, os vetores que toda a implementação deve reproduzir e a camada de transporte que as duas ferramentas Python partilham. Por si só não altera o comportamento de nenhuma delas: cada repositório adota-o passo a passo (ver docs/MIGRATION.md).

## 🏛️ Arquitetura

<p align="center">
  <img src="images/architecture.svg" alt="Arquitetura de URTC-COMMON: quem o usa, o que contém e de que depende" width="100%">
</p>

Como as partes deste repositório se encaixam: quem o usa, o que contém e de que depende. A imagem é desenhada a partir de `docs/architecture.json` e verificada com o código.

<!-- urtc-section:screenshots -->
## 🖼️ Capturas de ecrã

Capturadas numa bancada de testes com dados de exemplo inventados e sem qualquer instalação real por trás.

<p align="center">
  <img src="images/screenshots/conformance-and-describe.png" alt="A linha de comandos do protocolo" width="100%">
</p>

<p align="center"><em>Os vetores partilhados executados contra o pacote, e três identificadores explicados byte a byte.</em></p>
<!-- /urtc-section:screenshots -->

## 🚀 Início rápido

**Requisitos:** Python 3.10 ou superior; pytest e jsonschema para os testes; Node 22.18 ou superior para executar o TypeScript gerado contra os vetores (opcional)

```bash
python tools/generate_constants.py --check           # os ficheiros C, TypeScript e Python e a tabela estão atualizados
python tools/make_conformance.py --check             # os vetores estão atualizados
python -m urtc_common.cli conformance                # este pacote reproduz todos os vetores
python tools/vendor_copy.py check TARGET --source .  # uma cópia noutro repositório não foi editada à mão nem ficou desatualizada
python -m pytest tests -q                            # os testes unitários e a comparação com os repositórios ao lado deste
python -m mypy                                       # a verificação de tipos de urtc_common e urtc_ui
```

## 🧪 Testes

O conjunto tem 3913 testes (`python -m pytest tests -q`). Verificam a especificação contra o seu esquema, os ficheiros C, TypeScript e Python gerados contra o que os geradores escrevem, os vetores de conformidade em Python, em TypeScript com Node e em C com um compilador do anfitrião, o codec SLCAN e os transportes com simulações, a placa virtual, o fluxo de autoatualização assinada e a comparação com os repositórios clonados ao lado deste. Alguns testes são ignorados quando falta uma ferramenta opcional (Node, um compilador de C, PySide6) ou um repositório vizinho. `python -m mypy` verifica os tipos do pacote.

### Operação e ferramentas

* **Primeiro arranque de um programa atualizado:** `python -m urtc_common.launcher ROOT [-- arguments]` executa a versão para a qual aponta `current.txt` e volta sozinho à anterior se o primeiro arranque falhar (termina com erro antes de o programa avisar com `mark_started`). Se `URTC_UPDATE_FIRST_START_MIN_S` for definida com um número de segundos maior que zero, também se considera falhado um primeiro arranque que termine com o código 0 antes desse tempo; sem definir, com 0 ou com um valor negativo nada muda, pelo que um programa de linha de comandos que termina depressa de propósito não é afetado.

## 🏗️ Compilação e publicação

`build.sh` / `build.bat` instalam o pacote e executam os testes; `build-test.sh` / `build-test.bat` verificam sem alterar nenhuma versão; `run.sh` / `run.bat` arrancam a linha de comandos (`conformance`, `describe`, `decode`, `slcan`). Cada release anexa um pacote wheel Python assinado (`urtc-common`, que não está no PyPI), um arquivo de código-fonte assinado e o cabeçalho C gerado assinado, construídos de forma reprodutível por `tools/make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); veja [o guia do pacote](docs/PACKAGE.md).

## 📂 Estrutura do repositório

<p align="center">
  <img src="images/repository-structure.svg" alt="Estrutura do repositório URTC-COMMON" width="100%">
</p>

<details>
<summary>Versão em texto da árvore</summary>

```text
URTC-COMMON/
├── spec/                                            a especificação, os perfis de ferramenta, as versões e o catálogo de textos
├── src/urtc_common/                                 o pacote Python: protocolo, SLCAN, transportes, placa virtual e autoatualização
├── tools/                                           geradores com --check, vendor_copy.py e as verificações de CI partilhadas
├── docs/                                            contratos, formato, guia de migração e tabelas geradas
├── conformance/                                     os vetores partilhados
├── generated/                                       cabeçalho C, módulo TypeScript e cabeçalhos de vetores
├── firmware_base/                                   partes em C partilhadas pelos repositórios de firmware
├── qml/                                             janelas Qt Quick partilhadas pelos programas
├── tests/                                           testes unitários e a comparação com os repositórios vizinhos
├── .github/                                         fluxo de CI e modelos de issues e pull requests
├── images/                                          faixa, ícone, imagens e capturas do README
├── build.sh build.bat                               scripts de compilação
├── build-test.sh build-test.bat                     scripts de compilação e testes que não alteram nada no repositório
├── test.sh test.bat                                 executam os testes
├── run.sh run.bat                                   arrancam o programa
├── urtc.project.json                                manifesto: versão, papel, maturidade e comando de compilação
├── CHANGELOG.md                                     o que mudou em cada versão
├── SECURITY.md SUPPORT.md LICENSE                   política de segurança, suporte e licença
├── NOTICE                                           licenças das partes de terceiros que inclui
├── CONTRIBUTING.md CODE_OF_CONDUCT.md               como contribuir e código de conduta
├── .gitattributes .gitignore                        definições do Git
├── bump_version.py bump_manifest_version.py         scripts que sobem a versão
└── pyproject.toml requirements-dev.lock ruff.toml   pacote, ferramentas fixadas e definições de lint
```

</details>

## 🗺️ Roteiro e limites conhecidos

**Limites conhecidos hoje**

* Nada disto foi executado numa placa nem num adaptador CAN: os transportes são testados com simulações, e a especificação diz, para cada identificador, que implementações o definem, pelo que as lacunas se veem.
* Cada repositório leva apenas as partes de que precisa, como cópias bloqueadas; o que não leva continua a escrever à mão (ver docs/MIGRATION.md).
* Os testes que comparam a especificação com os outros repositórios leem o seu texto quando estão clonados ao lado deste, e são ignorados caso contrário.

**A seguir**

* Levar cada repositório para a especificação passo a passo ([guia de migração](docs/MIGRATION.md)).

## 🌍 Idiomas

O README e os textos existem em inglês, espanhol, francês, italiano, alemão, chinês, japonês e português europeu.

## 🔗 Projetos relacionados

O URTC é feito de repositórios independentes, cada um com a sua versão, os seus testes e o seu README. Esta é a família, por grupos:

* **URTC Tool Platform:**
  * [URTC](https://github.com/JuanenRac/URTC) - firmware da placa da cabeça de ferramenta (25 perfis de ferramenta, bootloader CAN) e a referência do protocolo CAN.
  * **URTC-COMMON** (este repositório) - o protocolo CAN escrito uma só vez como dados (especificação, tabelas geradas, vetores de conformidade) e o código que os programas partilham.
  * [URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER) - ferramenta de ambiente de trabalho que atualiza o firmware da placa por CAN ou por SWD/JTAG.
  * [URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY) - gateway à frente do barramento CAN: só deixa passar os identificadores de uma lista, limita a sua frequência e pede uma chave de sessão.
  * [URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK) - lógica em C independente do hardware e protocolo de comandos para um suporte de ferramentas com pré-aquecimento e acompanhamento do ciclo de vida.
  * [URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER) - tester de ambiente de trabalho do barramento CAN em direto que mostra os controlos e a telemetria do perfil de ferramenta que uma placa reporta.
  * [URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL) - protocolo de tramas de sensor em C e um acompanhante em Python térmico/RGB para uma cabeça de ferramenta de inspeção.
  * [URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO) - aplicação de navegador que grava e testa a placa por Web Serial e SLCAN, sem instalar nada.
* **Ecosystem Operations:**
  * [URTC-DEVTOOLS](https://github.com/JuanenRac/URTC-DEVTOOLS) - as ferramentas de repositório partilhadas da família como um conjunto com versão e um ficheiro de bloqueio que distingue uma cópia editada de uma desatualizada.
  * [URTC-DOCS](https://github.com/JuanenRac/URTC-DOCS) - arquitetura, interfaces, base de segurança e catálogo gerado do ecossistema, mais as ferramentas que comparam todos os repositórios.
  * [URTC-UPDATER](https://github.com/JuanenRac/URTC-UPDATER) - ferramenta de ambiente de trabalho que deteta, instala e atualiza os repositórios da família URTC, uma ação explícita de cada vez.

**Projetos irmãos (independentes, com a mesma base e as mesmas ferramentas):**

* **[HYDRA-UMC-DOCS](https://github.com/JuanenRac/HYDRA-UMC-DOCS)** - projeto irmão: o centro de documentação do HYDRA-UMC, um ecossistema independente que partilha a base e as ferramentas com este
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - projeto irmão: o centro de documentação do A.R.M.O.R., o ecossistema de segurança, também independente e sobre a mesma base
* **[JuanenRac](https://github.com/JuanenRac/JuanenRac)** - o perfil e o painel de estado de todos os ecossistemas

## 📚 Documentação

Onde ler mais:

* [Contratos: o que cada implementação deve fazer e as lacunas conhecidas](docs/CONTRACTS.md)
* [Formato da especificação e como a alterar](docs/SPEC_FORMAT.md)
* [Migração: como cada repositório a adota](docs/MIGRATION.md)
* [Tabela do protocolo: cada identificador e quem o implementa](docs/PROTOCOL_TABLE.md)
* [Várias cabeças de ferramenta num barramento](docs/MULTINODE.md)
* [Registo de alterações deste repositório](CHANGELOG.md)
* [Licença (GPL-3.0-or-later)](LICENSE)
* Perguntas, ideias e relatórios: electrohobby3d@gmail.com

## 🤝 Contribuir e comunidade

* Antes de um pull request execute `URTC_CI=1 python tools/ci_validate.py`: tem de passar. Veja [CONTRIBUTING.md](CONTRIBUTING.md) e o [código de conduta](CODE_OF_CONDUCT.md).
* O README existe em oito idiomas: uma alteração ao texto faz-se nos oito ficheiros, e as secções partilhadas com outros repositórios são escritas por `tools/readme_sections.py` do URTC-COMMON.
* Não descreva como a funcionar numa placa aquilo que só foi compilado.
* Comunique uma vulnerabilidade em privado: [SECURITY.md](SECURITY.md). Perguntas, ideias e relatórios: electrohobby3d@gmail.com ([SUPPORT.md](SUPPORT.md)).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENÇA

GPL-3.0-or-later - consulte [LICENSE](LICENSE).
