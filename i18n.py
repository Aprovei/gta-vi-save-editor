"""Internationalization — pt-BR, en, es."""
from __future__ import annotations

LANGS = ("pt-BR", "en", "es")

LANG_LABELS = {
    "pt-BR": "Português",
    "en": "English",
    "es": "Español",
}

_STRINGS = {
    "app.title": {
        "pt-BR": "Save Editor",
        "en": "Save Editor",
        "es": "Save Editor",
    },
    "nav.home": {"pt-BR": "Início", "en": "Home", "es": "Inicio"},
    "nav.character": {"pt-BR": "Personagem", "en": "Character", "es": "Personaje"},
    "nav.relationship": {"pt-BR": "Relacionamento", "en": "Relationship", "es": "Relación"},
    "nav.money": {"pt-BR": "Dinheiro", "en": "Money", "es": "Dinero"},
    "nav.inventory": {"pt-BR": "Inventário", "en": "Inventory", "es": "Inventario"},
    "nav.attributes": {"pt-BR": "Atributos", "en": "Attributes", "es": "Atributos"},
    "nav.stats": {"pt-BR": "Estatísticas", "en": "Stats", "es": "Estadísticas"},
    "nav.backups": {"pt-BR": "Backups", "en": "Backups", "es": "Copias"},
    "nav.language": {"pt-BR": "Idioma", "en": "Language", "es": "Idioma"},

    "page.home.title": {"pt-BR": "Início", "en": "Home", "es": "Inicio"},
    "page.home.sub": {
        "pt-BR": "Visão geral e atalhos do save",
        "en": "Save overview and shortcuts",
        "es": "Resumen y atajos del save",
    },
    "page.character.title": {"pt-BR": "Personagem", "en": "Character", "es": "Personaje"},
    "page.character.sub": {
        "pt-BR": "Identidade, relógio, vida e posição",
        "en": "Identity, clock, health and position",
        "es": "Identidad, reloj, vida y posición",
    },
    "page.relationship.title": {"pt-BR": "Relacionamento", "en": "Relationship", "es": "Relación"},
    "page.relationship.sub": {
        "pt-BR": "Jason, Lucia e travas do script",
        "en": "Jason, Lucia and script locks",
        "es": "Jason, Lucia y bloqueos del script",
    },
    "page.money.title": {"pt-BR": "Dinheiro", "en": "Money", "es": "Dinero"},
    "page.money.sub": {
        "pt-BR": "Carteira, presets e banco BuckMe",
        "en": "Wallet, presets and BuckMe bank",
        "es": "Cartera, presets y banco BuckMe",
    },
    "page.inventory.title": {"pt-BR": "Inventário", "en": "Inventory", "es": "Inventario"},
    "page.inventory.sub": {
        "pt-BR": "Itens, armas e munição",
        "en": "Items, weapons and ammo",
        "es": "Objetos, armas y munición",
    },
    "page.attributes.title": {"pt-BR": "Atributos", "en": "Attributes", "es": "Atributos"},
    "page.attributes.sub": {
        "pt-BR": "Os 37 atributos de cada personagem",
        "en": "The 37 attributes per character",
        "es": "Los 37 atributos de cada personaje",
    },
    "page.stats.title": {"pt-BR": "Estatísticas", "en": "Stats", "es": "Estadísticas"},
    "page.stats.sub": {
        "pt-BR": "Busca e edição de stats do save",
        "en": "Search and edit save stats",
        "es": "Buscar y editar estadísticas",
    },
    "page.backups.title": {"pt-BR": "Backups", "en": "Backups", "es": "Copias"},
    "page.backups.sub": {
        "pt-BR": "Duplicar, exportar e restaurar versões anteriores",
        "en": "Duplicate, export and restore previous versions",
        "es": "Duplicar, exportar y restaurar versiones",
    },

    "saves.title": {"pt-BR": "Saves", "en": "Saves", "es": "Partidas"},
    "saves.recent": {"pt-BR": "★ recente", "en": "★ newest", "es": "★ reciente"},
    "saves.open": {"pt-BR": "Abrir save", "en": "Open save", "es": "Abrir save"},
    "saves.duplicate": {"pt-BR": "Duplicar p/ outro slot", "en": "Duplicate to other slot", "es": "Duplicar a otro slot"},
    "saves.export": {"pt-BR": "Exportar", "en": "Export", "es": "Exportar"},
    "saves.folder": {"pt-BR": "Pasta", "en": "Folder", "es": "Carpeta"},
    "saves.none_open": {"pt-BR": "Nenhum save aberto", "en": "No save open", "es": "Ningún save abierto"},

    "action.save": {"pt-BR": "Gravar save", "en": "Save file", "es": "Guardar"},
    "action.mirror": {
        "pt-BR": "Espelhar no outro slot",
        "en": "Mirror to other slot",
        "es": "Espejar al otro slot",
    },
    "action.select": {"pt-BR": "Selecionar", "en": "Select", "es": "Seleccionar"},
    "action.back": {"pt-BR": "Voltar", "en": "Back", "es": "Atrás"},
    "action.refresh": {"pt-BR": "Atualizar", "en": "Refresh", "es": "Actualizar"},
    "action.browse": {"pt-BR": "Procurar", "en": "Browse", "es": "Buscar"},
    "action.rediscover": {"pt-BR": "Rebuscar", "en": "Scan again", "es": "Buscar de nuevo"},

    "profile.label": {"pt-BR": "PERFIL", "en": "PROFILE", "es": "PERFIL"},
    "profile.placeholder": {
        "pt-BR": "Pasta do perfil LARP",
        "en": "LARP profile folder",
        "es": "Carpeta del perfil LARP",
    },

    "setup.title": {
        "pt-BR": "Selecione a pasta\ndo seu save",
        "en": "Select your\nsave folder",
        "es": "Selecciona la carpeta\nde tu save",
    },
    "setup.body": {
        "pt-BR": "Não encontrei o LARP automaticamente.\nEscolha a pasta do perfil, data ou Larp —\neu resolvo o caminho certo.",
        "en": "Could not find LARP automatically.\nPick the profile, data or Larp folder —\nI'll resolve the right path.",
        "es": "No encontré LARP automáticamente.\nElige la carpeta del perfil, data o Larp —\nyo resuelvo la ruta correcta.",
    },
    "setup.pick": {"pt-BR": "Selecionar pasta", "en": "Choose folder", "es": "Elegir carpeta"},
    "setup.scan": {"pt-BR": "Buscar LARP neste PC", "en": "Scan this PC for LARP", "es": "Buscar LARP en este PC"},

    "home.ready": {
        "pt-BR": "Tudo pronto para editar",
        "en": "Ready to edit",
        "es": "Listo para editar",
    },
    "home.hint": {
        "pt-BR": "Use os cards abaixo ou os atalhos. Feche o jogo antes de gravar — o backup .bak é automático.",
        "en": "Use the cards or shortcuts below. Close the game before saving — .bak backups are automatic.",
        "es": "Usa las tarjetas o atajos. Cierra el juego antes de guardar — el backup .bak es automático.",
    },
    "home.overview": {"pt-BR": "LEONIDA  ·  OVERVIEW", "en": "LEONIDA  ·  OVERVIEW", "es": "LEONIDA  ·  OVERVIEW"},
    "metric.money": {"pt-BR": "Dinheiro", "en": "Money", "es": "Dinero"},
    "metric.health": {"pt-BR": "Vida", "en": "Health", "es": "Vida"},
    "metric.clock": {"pt-BR": "Relógio", "en": "Clock", "es": "Reloj"},
    "metric.slot": {"pt-BR": "Slot", "en": "Slot", "es": "Slot"},
    "metric.wallet": {"pt-BR": "carteira", "en": "wallet", "es": "cartera"},

    "footer.hint": {
        "pt-BR": "Feche o LARP antes de gravar  ·  Enter abre  ·  Esc fecha diálogos",
        "en": "Close LARP before saving  ·  Enter opens  ·  Esc closes dialogs",
        "es": "Cierra LARP antes de guardar  ·  Enter abre  ·  Esc cierra diálogos",
    },
}

_current = "pt-BR"


def get_lang() -> str:
    return _current


def set_lang(lang: str) -> str:
    global _current
    if lang not in LANGS:
        lang = "pt-BR"
    _current = lang
    return _current


def t(key: str, **kwargs) -> str:
    entry = _STRINGS.get(key)
    if not entry:
        return key
    text = entry.get(_current) or entry.get("en") or entry.get("pt-BR") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def nav_items():
    """(page_key, i18n_label_key, icon_name)."""
    return (
        ("inicio", "nav.home", "home"),
        ("personagem", "nav.character", "user"),
        ("rel", "nav.relationship", "heart"),
        ("money", "nav.money", "wallet"),
        ("items", "nav.inventory", "backpack"),
        ("attr", "nav.attributes", "sliders"),
        ("stats", "nav.stats", "chart"),
        ("backups", "nav.backups", "history"),
    )


def page_meta(key: str):
    mapping = {
        "inicio": ("page.home.title", "page.home.sub"),
        "personagem": ("page.character.title", "page.character.sub"),
        "rel": ("page.relationship.title", "page.relationship.sub"),
        "money": ("page.money.title", "page.money.sub"),
        "items": ("page.inventory.title", "page.inventory.sub"),
        "attr": ("page.attributes.title", "page.attributes.sub"),
        "stats": ("page.stats.title", "page.stats.sub"),
        "backups": ("page.backups.title", "page.backups.sub"),
    }
    title_k, sub_k = mapping.get(key, ("", ""))
    return (t(title_k) if title_k else key, t(sub_k) if sub_k else "")
