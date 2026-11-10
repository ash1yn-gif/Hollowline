# Hollowline

> A graveyard-inspired real-time chat application built with Flask, Python, and WebSockets.

## Project overview

Hollowline is a web-based real-time chat application designed to let users connect and communicate with one another through a simple, accessible interface.

The application provides users with a place to manage friendships, view their conversations, and exchange messages. Its primary purpose is to provide a functional messaging experience while exploring how frontend and backend technologies work together to create an interactive web application.

Hollowline combines a Python backend powered by Flask, an SQLite database for data persistence, and a frontend built with HTML, CSS, and JavaScript. WebSockets are used to support real-time communication between connected users, allowing messages to be delivered without relying entirely on repeated HTTP requests.

The application also features a distinctive graveyard-inspired visual theme, giving Hollowline its own identity through a dark interface and atmospheric design.

A typical use case involves a user logging into their account, opening their conversations, selecting a friend, and exchanging messages in real time.

The project focuses on personal communication and does not aim to be a full-scale commercial messaging platform.

## Technologies used

| Technology | Purpose |
|---|---|
| Python | Backend programming and application logic |
| Flask | Web framework and HTTP request handling |
| SQLite | Database and persistent storage |
| HTML | Application structure |
| CSS | Styling and responsive interface |
| JavaScript | Frontend interactions and dynamic behavior |
| WebSockets | Real-time communication between users |

## Features

- **User authentication:** Users can register and log into their accounts.
- **Friend system:** Users can connect with other users and manage their friendships.
- **Conversation management:** Users can view their existing conversations and select a friend to chat with.
- **Real-time messaging:** WebSocket communication enables messages to be exchanged between connected users.
- **Dark-themed interface:** A graveyard-inspired design gives the application a distinctive visual identity.

## Repository files

The application is organized around a Flask backend, frontend templates and static assets, and persistent database storage.

- Flask application: Handles application initialization, routes, requests, and communication between the frontend and backend.
- Templates: Contain the HTML pages rendered by Flask using Jinja.
- Static assets: Contain the CSS stylesheets, JavaScript files, and other frontend resources.
- Database: Stores persistent application data using SQLite.
- WebSocket handling Manages real-time connections and message communication between clients.
- README.md: Documents the project, its technologies, features, and design decisions.

## Design decisions

### 1. Flask as the backend framework

Hollowline uses Flask because it provides a lightweight way to build a Python web application without introducing the complexity of a larger framework.

Flask makes it possible to organize routes, handle user requests, render templates, and connect application logic with the database.

This approach keeps the backend relatively straightforward while allowing additional functionality to be introduced as the project grows.

### 2. SQLite for data persistence

SQLite was chosen as the database because it provides persistent relational storage without requiring a separate database server.

For a project of Hollowline's scale, it offers a practical solution for storing application data while keeping development and deployment relatively simple.

A larger application with more demanding concurrent database workloads might eventually benefit from a dedicated database server.

### 3. WebSockets for real-time messaging

One of the important implementation decisions was using WebSockets for chat communication.

Traditional HTTP requests follow a request-response model. Although techniques such as polling can periodically check for new messages, they introduce unnecessary repeated requests when nothing has changed.

WebSockets provide a persistent, bidirectional communication channel between the client and server. This allows communication to happen over an established connection rather than repeatedly initiating separate requests.

This makes WebSockets particularly suitable for a messaging application where users expect conversations to update quickly.

### 4. HTML, CSS, and JavaScript for the frontend

Hollowline uses standard web technologies to build its user interface.

HTML provides the structure, CSS handles the presentation, and JavaScript provides interactive behavior and communication with the backend.

Keeping these responsibilities separate makes the application easier to organize and maintain.

### 5. Graveyard-inspired visual identity

Rather than using a conventional messaging application aesthetic, Hollowline adopts a dark, graveyard-inspired visual theme.

The design choice gives the application a recognizable identity while maintaining a focused interface that keeps conversations easy to navigate.

## Current status

Hollowline currently includes:

- User registration and login.
- A friend and conversation interface.
- A messaging interface.
- WebSocket-based real-time communication.
- A custom dark-themed frontend.
- Flask backend integration.
- SQLite database integration.

The project was developed as a learning experience to explore full-stack web development, backend architecture, database integration, and real-time communication.

## What I learned

Building Hollowline helped me understand how different parts of a web application work together.

Some of the most important concepts I explored during development included:

- Building backend functionality with Flask and Python.
- Managing persistent application data with SQLite.
- Connecting frontend interfaces to backend routes.
- Using JavaScript to create interactive web experiences.
- Understanding real-time communication through WebSockets.
- Organizing a web application into separate responsibilities.
- Debugging problems that occur when multiple technologies interact.

Hollowline represents my progression from learning individual programming concepts to combining them into a functioning web application.

---

**Hollowline — A place to connect, one message at a time.**