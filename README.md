# Cliente HTTP/1.1 con interfaz grafica

Aplicación de escritorio en Python (Tkinter) que permite enviar solicitudes HTTP/1.1 (GET y HEAD), visualizar la solicitud enviada, los headers de respuesta y el contenido devuelto por el servidor. Incluye manejo basico de redirecciones y una interfaz simple

## Caracteristicas

- Envio de solicitudes GET y HEAD
- Visualizacion de la solicitud enviada
- Visualizacion de headers de respuesta y contenido
- Manejo automatico de redirecciones (301, 302, 303, 307, 308)
- Interfaz grafica con pestañas para solicitud, headers y contenido

## Capturas

![Solicitud enviada](imagenes/imagen%201.png)
![Contenido](imagenes/imagen%202.png)
![Headers de respuesta](imagenes/imagen%203.png)

## Requisitos

- Python 3.8 o superior
- Sin dependencias externas (usa librerias estandar de Python)

## Instalación

1. Clona el repositorio o descarga el codigo.
2. Abre una terminal en la carpeta del proyecto.

## Como levantar el proyecto

Ejecuta el archivo principal:

```bash
py cliente.py
```

## Uso

1. Escribe una URL completa o sin esquema (por ejemplo, `https://www.ucab.edu.ve` o `www.ucab.edu.ve`)
2. Haz clic en **GET** o **HEAD**
3. Revisa las pestañas:
   - **Solicitud Enviada**: muestra el request completo
   - **Header de Respuesta**: muestra la linea de estado y headers
   - **Contenido**: muestra el body si el metodo es GET
4. El botón **Limpiar** reinicia todos los campos

## Estructura del proyecto

```
.
├── cliente.py
├── imagenes/
│   ├── imagen 1.png
│   ├── imagen 2.png
│   └── imagen 3.png
└── README.md
```

## Notas

- El cliente usa HTTP/1.1 con `Connection: close`.
- Si la respuesta es HEAD, no se muestra contenido en la pestana de **Contenido**.

## Licencia

Este proyecto es academico y se comparte solo con fines educativos
