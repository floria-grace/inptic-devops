from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time
import random

app = Flask(__name__)

# Métriques Prometheus
REQUEST_COUNT = Counter('app_request_count', 'Nombre total de requêtes', ['endpoint', 'method'])
REQUEST_DURATION = Histogram('app_request_duration_seconds', 'Durée des requêtes', ['endpoint'])
ACTIVE_STUDENTS = Counter('app_active_students', 'Nombre d\'étudiants actifs')

# Base de données simulée
students = [
    {"id": 1, "name": "Alice", "age": 20, "course": "Informatique", "active": True},
    {"id": 2, "name": "Bob", "age": 22, "course": "Réseaux", "active": True},
    {"id": 3, "name": "Charlie", "age": 21, "course": "Cybersécurité", "active": False},
    {"id": 4, "name": "Diana", "age": 23, "course": "Développement Web", "active": True},
    {"id": 5, "name": "Eve", "age": 20, "course": "Base de données", "active": False}
]

# Compteur d'étudiants actifs
active_count = sum(1 for s in students if s["active"])
ACTIVE_STUDENTS.inc(active_count)

@app.route('/')
def index():
    REQUEST_COUNT.labels(endpoint='/', method='GET').inc()
    return jsonify({
        "message": "Bienvenue sur l'API INPTIC",
        "version": "2.0",
        "endpoints": [
            "/students",
            "/students/<id>",
            "/students/active",
            "/metrics",
            "/health"
        ]
    })

@app.route('/students')
def get_students():
    REQUEST_COUNT.labels(endpoint='/students', method='GET').inc()
    return jsonify({
        "total": len(students),
        "students": students
    })

@app.route('/students/<int:student_id>')
def get_student(student_id):
    REQUEST_COUNT.labels(endpoint='/students/<id>', method='GET').inc()
    
    for student in students:
        if student["id"] == student_id:
            return jsonify(student)
    
    return jsonify({"error": "Étudiant non trouvé"}), 404

@app.route('/students/active')
def get_active_students():
    REQUEST_COUNT.labels(endpoint='/students/active', method='GET').inc()
    
    active_students = [s for s in students if s["active"]]
    return jsonify({
        "total_active": len(active_students),
        "active_students": active_students
    })

@app.route('/students', methods=['POST'])
def add_student():
    REQUEST_COUNT.labels(endpoint='/students', method='POST').inc()
    
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({"error": "Nom requis"}), 400
    
    new_id = max([s["id"] for s in students]) + 1 if students else 1
    
    new_student = {
        "id": new_id,
        "name": data.get('name'),
        "age": data.get('age', 20),
        "course": data.get('course', 'Informatique'),
        "active": data.get('active', True)
    }
    
    students.append(new_student)
    
    if new_student["active"]:
        ACTIVE_STUDENTS.inc()
    
    return jsonify(new_student), 201

@app.route('/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    REQUEST_COUNT.labels(endpoint='/students/<id>', method='PUT').inc()
    
    for student in students:
        if student["id"] == student_id:
            data = request.get_json()
            was_active = student["active"]
            
            student.update({
                "name": data.get('name', student['name']),
                "age": data.get('age', student['age']),
                "course": data.get('course', student['course']),
                "active": data.get('active', student['active'])
            })
            
            # Mettre à jour le compteur d'étudiants actifs
            if not was_active and student["active"]:
                ACTIVE_STUDENTS.inc()
            elif was_active and not student["active"]:
                ACTIVE_STUDENTS.dec()
            
            return jsonify(student)
    
    return jsonify({"error": "Étudiant non trouvé"}), 404

@app.route('/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    REQUEST_COUNT.labels(endpoint='/students/<id>', method='DELETE').inc()
    
    for i, student in enumerate(students):
        if student["id"] == student_id:
            if student["active"]:
                ACTIVE_STUDENTS.dec()
            students.pop(i)
            return jsonify({"message": "Étudiant supprimé"})
    
    return jsonify({"error": "Étudiant non trouvé"}), 404

@app.route('/health')
def health_check():
    REQUEST_COUNT.labels(endpoint='/health', method='GET').inc()
    return jsonify({"status": "healthy", "timestamp": time.time()})

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint non trouvé"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Erreur interne du serveur"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
