import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

# ============================================================
# 1. BASE DE CONOCIMIENTOS (Simulando RAG y Catálogo)
# ============================================================

# Catálogo de Componentes Transversales (Librerías, Auth, Cloud, etc.)
# ============================================================
# 1. COMPONENTS_DB EXPANDIDA (20 Elementos Transversales)
# ============================================================

COMPONENTS_DB = {
    # --- ÁREA DE IDENTIDAD Y SEGURIDAD ---
    "AUTH-SDK": {
        "owner": "Ciberseguridad", 
        "repo": "git/auth-internal-sdk", 
        "criticality": "High",
        "description": "SDK para autenticación OIDC y gestión de tokens JWT."
    },
    "VAULT-CONN": {
        "owner": "Ciberseguridad", 
        "repo": "git/hashicorp-vault-wrapper", 
        "criticality": "High",
        "description": "Componente para la gestión de secretos y certificados en tiempo de ejecución."
    },
    "CYPHER-LIB": {
        "owner": "Ciberseguridad", 
        "repo": "git/standard-encryption-lib", 
        "criticality": "Medium",
        "description": "Librería de cifrado simétrico/asimétrico alineada con normativas internas."
    },

    # --- ÁREA DE OBSERVABILIDAD Y LOGS ---
    "LOG-PROX": {
        "owner": "Observabilidad", 
        "repo": "git/logging-fluentd-lib", 
        "criticality": "Medium",
        "description": "Proxy de logs para estandarización de trazas en formato JSON."
    },
    "METRIC-COL": {
        "owner": "Observabilidad", 
        "repo": "git/prometheus-metrics-exporter", 
        "criticality": "Low",
        "description": "Exportador de métricas personalizadas para dashboards de Grafana."
    },
    "TRACE-AGENT": {
        "owner": "Observabilidad", 
        "repo": "git/opentelemetry-wrapper", 
        "criticality": "Medium",
        "description": "Implementación de trazabilidad distribuida (Tracing) para microservicios."
    },

    # --- ÁREA DE COMUNICACIONES Y MENSAJERÍA ---
    "MQ-COMM": {
        "owner": "Arquitectura", 
        "repo": "git/rabbitmq-bus-client", 
        "criticality": "High",
        "description": "Bus de eventos para comunicación asíncrona entre dominios."
    },
    "KAFKA-STREAM": {
        "owner": "Arquitectura", 
        "repo": "git/kafka-shared-cluster", 
        "criticality": "High",
        "description": "Cliente para procesamiento de flujos de datos en tiempo real."
    },
    "API-GW-CFG": {
        "owner": "Arquitectura", 
        "repo": "git/kong-gateway-templates", 
        "criticality": "High",
        "description": "Plantillas de configuración para exposición de APIs en el Gateway corporativo."
    },

    # --- ÁREA DE DATOS Y PERSISTENCIA ---
    "DB-ORM-BASE": {
        "owner": "Datos", 
        "repo": "git/sqlalchemy-base-models", 
        "criticality": "Medium",
        "description": "Modelos base de ORM con auditoría integrada (creado_por, fecha_mod)."
    },
    "REDIS-CACHE": {
        "owner": "Datos", 
        "repo": "git/redis-cluster-manager", 
        "criticality": "Medium",
        "description": "Capa de abstracción para caché distribuida y semáforos."
    },
    "S3-STORAGE": {
        "owner": "Cloud/DevOps", 
        "repo": "git/aws-s3-file-manager", 
        "criticality": "Medium",
        "description": "Gestor de persistencia de objetos en buckets S3 con políticas de retención."
    },

    # --- ÁREA DE FRONTEND Y UX (Design System) ---
    "UI-COMP-LIB": {
        "owner": "Frontend-Core", 
        "repo": "git/shared-react-components", 
        "criticality": "Low",
        "description": "Librería de componentes UI (Botones, Modales, Tablas) de la marca."
    },
    "FORMS-VALID": {
        "owner": "Frontend-Core", 
        "repo": "git/validator-js-internal", 
        "criticality": "Low",
        "description": "Motor de validación de formularios conforme a reglas de negocio."
    },

    # --- ÁREA DE INFRAESTRUCTURA Y DESPLIEGUE ---
    "CI-PIPELINE": {
        "owner": "DevOps", 
        "repo": "git/jenkins-shared-library", 
        "criticality": "High",
        "description": "Scripts compartidos para construcción, test y despliegue (CI/CD)."
    },
    "K8S-DEPLOY": {
        "owner": "DevOps", 
        "repo": "git/helm-charts-templates", 
        "criticality": "High",
        "description": "Plantillas Helm estandarizadas para despliegue en Kubernetes."
    },
    "TERRA-MOD": {
        "owner": "DevOps", 
        "repo": "git/terraform-modules-provider", 
        "criticality": "Medium",
        "description": "Módulos de infraestructura como código (IaC) para provisión de recursos."
    },

    # --- ÁREA DE COMUNICACIÓN EXTERNA ---
    "MAIL-RELAY": {
        "owner": "Comunicaciones", 
        "repo": "git/internal-smtp-service", 
        "criticality": "Low",
        "description": "Servicio de envío de correos corporativos y notificaciones push."
    },
    "SMS-GATE": {
        "owner": "Comunicaciones", 
        "repo": "git/sms-provider-wrapper", 
        "criticality": "Low",
        "description": "Integración con proveedores externos para envío de SMS (2FA)."
    },
    "PDF-GEN": {
        "owner": "Arquitectura", 
        "repo": "git/pdf-reporting-service", 
        "criticality": "Low",
        "description": "Microservicio transversal para la generación de informes PDF oficiales."
    },
}

# Simulación de fragmentos de documentación para RAG
DOCUMENTATION_SNIPPETS = {
    # --- [SEGURIDAD & IDENTIDAD] ---
    "AUTH-SDK": "Error 401: El token ha expirado. Renueve usando el refresh_token. Error 403: El usuario no tiene el scope 'internal_api'.",
    "VAULT-CONN": "Para rotar credenciales, use el comando vault.rotate(). Los certificados se almacenan en /etc/ssl/certs/internal.",
    "CYPHER-LIB": "Use exclusivamente AES-256-GCM para datos en reposo. Evite el uso de MD5 o SHA-1 para hashing de contraseñas.",
    "SSO-GATE": "La redirección tras el login debe estar en la 'allow-list' del dashboard de seguridad para evitar errores de CORS.",

    # --- [OBSERVABILIDAD] ---
    "LOG-PROX": "Estructura requerida: { 'level': str, 'app_id': str, 'trace_id': str, 'message': str }. El campo timestamp es automático.",
    "METRIC-COL": "Las métricas tipo 'Counter' no deben resetearse. Use 'Gauge' para valores que fluctúan como memoria o CPU.",
    "TRACE-AGENT": "Inyecte el 'traceparent' header en todas las peticiones HTTP salientes para mantener la trazabilidad distribuida.",
    "ALERTER-BOT": "Las alertas críticas se envían a PagerDuty. Las informativas van al canal #ops-notifications en Slack.",

    # --- [ARQUITECTURA & BUS DE DATOS] ---
    "MQ-COMM": "El 'prefetch_count' está limitado a 10 por consumidor para evitar saturación del broker de RabbitMQ.",
    "KAFKA-STREAM": "Defina siempre un 'group_id' único. Los mensajes de más de 1MB serán rechazados por el cluster compartido.",
    "API-GW-CFG": "El rate-limiting por defecto es de 1000 req/min. Solicite excepción si su microservicio requiere mayor caudal.",
    "GRPC-PROTO": "Mantenga la retrocompatibilidad: nunca cambie los números de tag de los campos existentes en archivos .proto.",

    # --- [DATOS & PERSISTENCIA] ---
    "DB-ORM-BASE": "No use 'Session.commit()' dentro de bucles. Prefiera el uso de context managers para asegurar el rollback en fallos.",
    "REDIS-CACHE": "El TTL (Time-To-Live) por defecto es de 3600 segundos. Use claves con prefijo 'app_name:module:key'.",
    "S3-STORAGE": "Active el cifrado SSE-S3 en el upload. Los nombres de archivos no deben contener espacios ni caracteres especiales.",
    "DB-MIGRATOR": "Las migraciones DDL deben ser ejecutadas en ventanas de bajo tráfico. Prohibido el uso de 'SELECT *' en scripts.",

    # --- [DEVOPS & CLOUD] ---
    "CI-PIPELINE": "Si el stage de 'SonarQube' falla, el despliegue se bloquea. El umbral mínimo de cobertura es 80%.",
    "K8S-DEPLOY": "Defina 'resources.limits' para evitar el desalojo del pod por el OOM Killer (Out Of Memory).",
    "TERRA-MOD": "No guarde el 'terraform.tfstate' localmente; use el backend configurado en el bucket S3 de infraestructura.",
    "CONTAINER-REG": "Use solo imágenes base oficiales del catálogo interno (artifactory.company.com/base-images).",

    # --- [FRONTEND & UX] ---
    "UI-COMP-LIB": "El componente 'DataTable' requiere un array de objetos con una propiedad 'id' única para el renderizado eficiente.",
    "FORMS-VALID": "La validación 'is_email' sigue el estándar RFC 5322. Use el hook 'useInternalValidation' en React.",
    "THEME-CORE": "Use variables CSS (--color-primary) en lugar de valores hexadecimales para soportar el modo oscuro.",

    # --- [COMUNICACIONES] ---
    "MAIL-RELAY": "Límite de adjuntos: 10MB. Para archivos más grandes, suba a S3 y envíe un enlace temporal.",
    "SMS-GATE": "Los mensajes internacionales requieren el prefijo '+' seguido del código de país. Límite de 160 caracteres.",
    "PDF-GEN": "Las fuentes corporativas están embebidas. Use el template 'official_invoice.html' para facturación.",
    
    # --- [EXTENSIBILIDAD ADICIONAL] ---
    "DATA-LAKE-ING": "Los datos deben enviarse en formato Parquet. El esquema debe estar registrado en el Glue Catalog.",
    "SEC-SCANNER": "La herramienta de SAST se ejecuta cada noche. Los hallazgos de severidad 'High' deben corregirse en < 5 días.",
    "LB-INTERNAL": "El balanceador de carga usa el algoritmo Round Robin. Configure el health-check en la ruta /health.",
    "CDN-EDGE": "Para invalidar la caché de un asset, use el script 'purge-cdn.sh' pasando el path completo del recurso."
}

# ============================================================
# 2. HERRAMIENTAS TÉCNICAS (Triage & RAG)
# ============================================================

@tool
def query_technical_docs(component_name: str) -> str:
    """Consulta la documentación técnica (RAG) de un componente transversal.
    Úsalo para resolver dudas de uso, configuración o errores conocidos.
    """
    snippet = DOCUMENTATION_SNIPPETS.get(component_name)
    if not snippet:
        return f"No se encontró documentación específica para '{component_name}'. Proceder a escalado L2."
    return f"Resultado RAG para {component_name}: {snippet}"

@tool
def check_component_info(component_id: str) -> str:
    """Obtiene información sobre el propietario y repositorio de un componente."""
    info = COMPONENTS_DB.get(component_id)
    if not info:
        return f"Componente {component_id} no identificado en el inventario transversal."
    return f"Ficha Técnica: Propietario: {info['owner']}, Criticidad: {info['criticality']}."

@tool
def escalate_to_specialist(component_id: str, issue_description: str, urgency: str) -> str:
    """Escala el ticket al Nivel 2 (L2) o Nivel 3 (L3).
    Úsalo si la documentación no resuelve el problema o si es un bug crítico detectado.
    """
    owner = COMPONENTS_DB.get(component_id, {}).get("owner", "Soporte General")
    return (
        f"ALERTA DE ESCALADO GENERADA:\n"
        f"Destino: Equipo de {owner}\n"
        f"Componente: {component_id}\n"
        f"Urgencia: {urgency}\n"
        f"Resumen para L2: {issue_description}\n"
        f"Estado: Ticket abierto en Jira y notificado en Slack."
    )

tools = [query_technical_docs, check_component_info, escalate_to_specialist]

# ============================================================
# 3. LLM Y PROMPT DE TRIAGE
# ============================================================

llm = ChatOllama(model="mistral", temperature=0)
llm_with_tools = llm.bind_tools(tools)

TRIAGE_SYSTEM_PROMPT = """Eres el Agente de Triage para el Departamento de Componentes Transversales.
Tu misión es filtrar las peticiones de los desarrolladores antes de que lleguen a los especialistas.

FLUJO DE TRABAJO:
1. Identifica el componente afectado (ej. AUTH-SDK).
2. Usa 'query_technical_docs' para intentar resolver el problema mediante RAG.
3. Si la documentación resuelve el problema, explica la solución al desarrollador de forma concisa.
4. Si la solución NO está en los docs, o el problema parece un BUG crítico del componente:
   - Usa 'check_component_info' para saber quién es el dueño.
   - Usa 'escalate_to_specialist' para transferir el problema al Nivel 2.
5. Siempre sé técnico, preciso y profesional.

REGLA DE ORO: No inventes soluciones. Si no está en el RAG, escala."""

# ============================================================
# 4. EL GRAFO (Flujo Multinivel)
# ============================================================

def support_assistant(state: MessagesState):
    messages = [SystemMessage(content=TRIAGE_SYSTEM_PROMPT)] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

tool_node = ToolNode(tools)

builder = StateGraph(MessagesState)
builder.add_node("assistant", support_assistant)
builder.add_node("tools", tool_node)

builder.add_edge(START, "assistant")
builder.add_conditional_edges("assistant", tools_condition)
builder.add_edge("tools", "assistant")

memory = InMemorySaver()
graph = builder.compile(checkpointer=memory)

print("🚀 Sistema de Triage de Componentes Transversales Cargado.")