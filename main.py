# Модель: Автоматизоване складання розкладу занять — Генетичний алгоритм (5 семестр)
# Автор: Акімов Андрій, група АІ-231

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime
import random
from typing import List, Dict, Tuple
import copy
import os

print("✅ Бібліотеки імпортовано успішно!")

# Зчитуємо MODE (непарний варіант → comfort)
MODE = os.environ.get("MODE", "comfort")

# Параметри залежно від MODE
if MODE == "comfort":
    DEFAULT_POPULATION = 100
    DEFAULT_ITERATIONS = 1000
    DEFAULT_MUTATION   = 0.1
elif MODE == "eco":
    DEFAULT_POPULATION = 50
    DEFAULT_ITERATIONS = 300
    DEFAULT_MUTATION   = 0.2
else:
    DEFAULT_POPULATION = 100
    DEFAULT_ITERATIONS = 1000
    DEFAULT_MUTATION   = 0.1

print(f"🔧 Режим роботи: MODE={MODE}")
print(f"   Популяція:   {DEFAULT_POPULATION}")
print(f"   Ітерації:    {DEFAULT_ITERATIONS}")
print(f"   Мутація:     {DEFAULT_MUTATION}")


class ScheduleData:
    def __init__(self):
        self.num_lecturers = 15
        self.num_subjects = 30
        self.num_rooms = 12
        self.num_groups = 10
        self.days = 5
        self.slots_per_day = 6
        self.total_slots = self.days * self.slots_per_day
        self.lecturers = self._generate_lecturers()
        self.subjects  = self._generate_subjects()
        self.rooms     = self._generate_rooms()
        self.groups    = self._generate_groups()

    def _generate_lecturers(self):
        lecturers = []
        for i in range(self.num_lecturers):
            lecturers.append({'id': i, 'name': f'Викладач_{i+1}',
                'preferred_slots': random.sample(range(self.total_slots), random.randint(5, 15))})
        return lecturers

    def _generate_subjects(self):
        subjects = []
        types = ['Лекція', 'Практика', 'Лабораторна']
        for i in range(self.num_subjects):
            subjects.append({'id': i, 'name': f'Дисципліна_{i+1}', 'type': random.choice(types),
                'lecturer_id': random.randint(0, self.num_lecturers - 1),
                'group_id': random.randint(0, self.num_groups - 1), 'hours': random.choice([2, 4])})
        return subjects

    def _generate_rooms(self):
        rooms = []
        types = ["Лекційна", "Комп'ютерна", 'Лабораторія']
        for i in range(self.num_rooms):
            rooms.append({'id': i, 'name': f'Ауд_{100+i}',
                'capacity': random.randint(20, 50), 'type': random.choice(types)})
        return rooms

    def _generate_groups(self):
        groups = []
        for i in range(self.num_groups):
            groups.append({'id': i, 'name': f'Група_{i+1}', 'size': random.randint(15, 30)})
        return groups


class ScheduleOptimizer:
    def __init__(self, data: ScheduleData):
        self.data = data
        self.lambda1 = 1000
        self.lambda2 = 10
        self.lambda3 = 1
        self.population_size = int(os.environ.get('POPULATION_SIZE', DEFAULT_POPULATION))
        self.max_iterations  = int(os.environ.get('MAX_ITERATIONS', DEFAULT_ITERATIONS))
        self.mutation_rate   = float(os.environ.get('MUTATION_RATE', DEFAULT_MUTATION))
        self.tournament_size = 3
        self.history: List[Dict] = []

    def create_random_schedule(self) -> List[Dict]:
        schedule = []
        for subject in self.data.subjects:
            assignment = {
                'subject_id': subject['id'], 'subject_name': subject['name'],
                'lecturer_id': subject['lecturer_id'],
                'lecturer_name': self.data.lecturers[subject['lecturer_id']]['name'],
                'group_id': subject['group_id'],
                'group_name': self.data.groups[subject['group_id']]['name'],
                'room_id': random.randint(0, self.data.num_rooms - 1),
                'time_slot': random.randint(0, self.data.total_slots - 1),
                'type': subject['type']
            }
            schedule.append(assignment)
        return schedule

    def check_conflicts(self, schedule: List[Dict]) -> int:
        conflicts = 0
        for slot in range(self.data.total_slots):
            lec = [s['lecturer_id'] for s in schedule if s['time_slot'] == slot]
            conflicts += max(0, len(lec) - len(set(lec)))
            rooms = [s['room_id'] for s in schedule if s['time_slot'] == slot]
            conflicts += max(0, len(rooms) - len(set(rooms)))
            groups = [s['group_id'] for s in schedule if s['time_slot'] == slot]
            conflicts += max(0, len(groups) - len(set(groups)))
        for lecturer_id in range(self.data.num_lecturers):
            for day in range(self.data.days):
                day_start = day * self.data.slots_per_day
                day_end   = day_start + self.data.slots_per_day
                classes = [s for s in schedule if s['lecturer_id'] == lecturer_id
                           and day_start <= s['time_slot'] < day_end]
                if len(classes) > 4:
                    conflicts += len(classes) - 4
        return conflicts

    def calculate_gaps(self, schedule: List[Dict]) -> int:
        gaps = 0
        for lecturer_id in range(self.data.num_lecturers):
            for day in range(self.data.days):
                day_start = day * self.data.slots_per_day
                day_end   = day_start + self.data.slots_per_day
                slots = sorted([s['time_slot'] for s in schedule
                                if s['lecturer_id'] == lecturer_id
                                and day_start <= s['time_slot'] < day_end])
                if len(slots) > 1:
                    for i in range(len(slots) - 1):
                        gaps += max(0, slots[i+1] - slots[i] - 1)
        return gaps

    def calculate_preferences(self, schedule: List[Dict]) -> int:
        deviation = 0
        for assignment in schedule:
            lecturer  = self.data.lecturers[assignment['lecturer_id']]
            preferred = lecturer['preferred_slots']
            if assignment['time_slot'] not in preferred:
                deviation += min(abs(assignment['time_slot'] - p) for p in preferred)
        return deviation

    def objective_function(self, schedule: List[Dict]) -> float:
        return (self.lambda1 * self.check_conflicts(schedule) +
                self.lambda2 * self.calculate_gaps(schedule) +
                self.lambda3 * self.calculate_preferences(schedule))

    def tournament_selection(self, population: List, fitness_scores: List) -> List:
        selected = []
        for _ in range(len(population) // 2):
            tournament = random.sample(list(zip(population, fitness_scores)), self.tournament_size)
            winner = min(tournament, key=lambda x: x[1])
            selected.append(copy.deepcopy(winner[0]))
        return selected

    def crossover(self, p1: List[Dict], p2: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        point = random.randint(1, len(p1) - 1)
        return p1[:point] + p2[point:], p2[:point] + p1[point:]

    def mutate(self, schedule: List[Dict]) -> List[Dict]:
        if random.random() < self.mutation_rate:
            i, j = random.sample(range(len(schedule)), 2)
            schedule[i]['time_slot'], schedule[j]['time_slot'] = schedule[j]['time_slot'], schedule[i]['time_slot']
        return schedule

    def local_search(self, schedule: List[Dict]) -> List[Dict]:
        improved = True
        iterations = 0
        while improved and iterations < 50:
            improved = False
            current_score = self.objective_function(schedule)
            for i in range(len(schedule)):
                for j in range(i + 1, len(schedule)):
                    schedule[i]['time_slot'], schedule[j]['time_slot'] = schedule[j]['time_slot'], schedule[i]['time_slot']
                    if self.objective_function(schedule) < current_score:
                        current_score = self.objective_function(schedule)
                        improved = True
                        break
                    else:
                        schedule[i]['time_slot'], schedule[j]['time_slot'] = schedule[j]['time_slot'], schedule[i]['time_slot']
                if improved:
                    break
            iterations += 1
        return schedule

    def optimize(self) -> List[Dict]:
        print("🔄 Початок оптимізації...\n")
        population = [self.create_random_schedule() for _ in range(self.population_size)]
        best_schedule = None
        best_score = float('inf')
        for generation in range(self.max_iterations):
            fitness_scores = [self.objective_function(ind) for ind in population]
            min_score = min(fitness_scores)
            if min_score < best_score:
                best_score = min_score
                best_schedule = copy.deepcopy(population[fitness_scores.index(min_score)])
            self.history.append({'generation': generation, 'best_score': best_score,
                'avg_score': np.mean(fitness_scores), 'conflicts': self.check_conflicts(best_schedule)})
            if generation % 100 == 0:
                print(f"📊 Покоління {generation}: Score={best_score:.0f}, Конфлікти={self.check_conflicts(best_schedule)}")
            if self.check_conflicts(best_schedule) == 0:
                print(f"\n✅ Оптимальний розклад знайдено на поколінні {generation}!")
                break
            selected  = self.tournament_selection(population, fitness_scores)
            offspring = []
            for i in range(0, len(selected), 2):
                if i + 1 < len(selected):
                    c1, c2 = self.crossover(selected[i], selected[i+1])
                    offspring += [self.mutate(c1), self.mutate(c2)]
            all_ind    = population + offspring
            all_scores = [self.objective_function(ind) for ind in all_ind]
            population = [ind for ind, _ in sorted(zip(all_ind, all_scores), key=lambda x: x[1])[:self.population_size]]
        print("\n🔍 Локальний пошук...")
        best_schedule = self.local_search(best_schedule)
        print(f"\n🎯 Фінальний результат:")
        print(f"   Score:      {self.objective_function(best_schedule):.0f}")
        print(f"   Конфлікти: {self.check_conflicts(best_schedule)}")
        print(f"   Вікна:     {self.calculate_gaps(best_schedule)}")
        return best_schedule


class ScheduleVisualizer:
    def __init__(self, data: ScheduleData, optimizer: ScheduleOptimizer):
        self.data      = data
        self.optimizer = optimizer

    def print_schedule_text(self, schedule: List[Dict]):
        days = ['Понеділок', 'Вівторок', 'Середа', 'Четвер', "П'ятниця"]
        print("\n" + "=" * 70)
        print("📅  РОЗКЛАД ЗАНЯТЬ".center(70))
        print("=" * 70)
        for day in range(self.data.days):
            print(f"\n{'─'*70}")
            print(f"  {days[day].upper()}")
            print(f"{'─'*70}")
            for slot in range(self.data.slots_per_day):
                time_slot = day * self.data.slots_per_day + slot
                classes   = [s for s in schedule if s['time_slot'] == time_slot]
                if classes:
                    print(f"\n  Пара {slot+1}:")
                    for c in classes:
                        room = self.data.rooms[c['room_id']]
                        print(f"    🎓 {c['group_name']}: {c['subject_name']} ({c['type']}) | 👨‍🏫 {c['lecturer_name']} | 🚪 {room['name']}")
        print("\n" + "=" * 70)

    def plot_convergence(self):
        history = pd.DataFrame(self.optimizer.history)
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        fig.patch.set_facecolor('white')
        axes[0].plot(history['generation'], history['best_score'], label='Краще', linewidth=3, color='#1976d2', marker='o', markersize=4, markevery=50)
        axes[0].plot(history['generation'], history['avg_score'], label='Середнє', linewidth=2, color='#ff9800', linestyle='--', alpha=0.7)
        axes[0].set_xlabel('Покоління', fontsize=13, fontweight='bold')
        axes[0].set_ylabel('Значення функції', fontsize=13, fontweight='bold')
        axes[0].set_title(f'Збіжність алгоритму (MODE={MODE})', fontsize=15, fontweight='bold')
        axes[0].legend(fontsize=12)
        axes[0].grid(True, alpha=0.3, linestyle='--')
        axes[0].set_facecolor('#f8f9fa')
        for spine in ['top', 'right']: axes[0].spines[spine].set_visible(False)
        axes[1].plot(history['generation'], history['conflicts'], linewidth=3, color='#d32f2f', marker='s', markersize=4, markevery=50)
        axes[1].set_xlabel('Покоління', fontsize=13, fontweight='bold')
        axes[1].set_ylabel('Кількість конфліктів', fontsize=13, fontweight='bold')
        axes[1].set_title('Динаміка конфліктів', fontsize=15, fontweight='bold')
        axes[1].grid(True, alpha=0.3, linestyle='--')
        axes[1].set_facecolor('#f8f9fa')
        for spine in ['top', 'right']: axes[1].spines[spine].set_visible(False)
        plt.tight_layout()
        plt.savefig('output/convergence.png', dpi=150, bbox_inches='tight')
        print("📊 Графік збережено: output/convergence.png")

    def plot_load_distribution(self, schedule: List[Dict]):
        days = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт']
        day_load = [0] * self.data.days
        for a in schedule: day_load[a['time_slot'] // self.data.slots_per_day] += 1
        lecturer_load = [0] * self.data.num_lecturers
        for a in schedule: lecturer_load[a['lecturer_id']] += 1
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        fig.patch.set_facecolor('white')
        bars1 = axes[0].bar(days, day_load, color='#4caf50', alpha=0.85, edgecolor='#2e7d32', linewidth=2)
        axes[0].set_xlabel('День тижня', fontsize=13, fontweight='bold')
        axes[0].set_ylabel('Кількість занять', fontsize=13, fontweight='bold')
        axes[0].set_title('Розподіл навантаження по днях', fontsize=15, fontweight='bold')
        axes[0].grid(axis='y', alpha=0.3, linestyle='--')
        axes[0].set_facecolor('#f8f9fa')
        for spine in ['top', 'right']: axes[0].spines[spine].set_visible(False)
        for bar in bars1:
            h = bar.get_height()
            axes[0].text(bar.get_x() + bar.get_width() / 2, h, f'{int(h)}', ha='center', va='bottom', fontsize=12, fontweight='bold')
        bars2 = axes[1].bar(range(self.data.num_lecturers), lecturer_load, color='#ff5722', alpha=0.85, edgecolor='#d84315', linewidth=2)
        axes[1].set_xlabel('Викладач ID', fontsize=13, fontweight='bold')
        axes[1].set_ylabel('Кількість занять', fontsize=13, fontweight='bold')
        axes[1].set_title('Навантаження викладачів', fontsize=15, fontweight='bold')
        axes[1].grid(axis='y', alpha=0.3, linestyle='--')
        axes[1].set_facecolor('#f8f9fa')
        for spine in ['top', 'right']: axes[1].spines[spine].set_visible(False)
        for bar in bars2:
            h = bar.get_height()
            axes[1].text(bar.get_x() + bar.get_width() / 2, h, f'{int(h)}', ha='center', va='bottom', fontsize=10, fontweight='bold')
        plt.tight_layout()
        plt.savefig('output/load_distribution.png', dpi=150, bbox_inches='tight')
        print("📊 Графік збережено: output/load_distribution.png")

    def generate_report(self, schedule: List[Dict]):
        conflicts   = self.optimizer.check_conflicts(schedule)
        gaps        = self.optimizer.calculate_gaps(schedule)
        preferences = self.optimizer.calculate_preferences(schedule)
        max_pref_dev = len(schedule) * self.data.total_slots
        satisfaction = (1 - preferences / max_pref_dev) * 100
        status = "✅ НЕМАЄ" if conflicts == 0 else f"⚠️  {conflicts}"
        print("\n" + "=" * 60)
        print("📊  ЗВІТ ПРО РЕЗУЛЬТАТИ ОПТИМІЗАЦІЇ".center(60))
        print("=" * 60)
        print(f"  📅 Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
        print(f"  🔧 Режим: MODE={MODE}")
        print(f"\n  📈 МЕТРИКИ ЯКОСТІ")
        print(f"  {'─'*40}")
        print(f"  Конфлікти ресурсів:       {status}")
        print(f"  Кількість вікон:           {gaps}")
        print(f"  Задоволеність викладачів:  {satisfaction:.1f}%")
        print(f"\n  ⚙️  ПАРАМЕТРИ СИСТЕМИ")
        print(f"  {'─'*40}")
        print(f"  Викладачів:     {self.data.num_lecturers}")
        print(f"  Дисциплін:      {self.data.num_subjects}")
        print(f"  Аудиторій:      {self.data.num_rooms}")
        print(f"  Груп:           {self.data.num_groups}")
        print(f"\n  🤖 АЛГОРИТМ")
        print(f"  {'─'*40}")
        print(f"  Метод:             Генетичний алгоритм + Локальний пошук")
        print(f"  Розмір популяції:  {self.optimizer.population_size}")
        print(f"  Виконано ітерацій: {len(self.optimizer.history)}")
        print("=" * 60)


def main():
    os.makedirs('output', exist_ok=True)
    print("=" * 60)
    print("🚀 АВТОМАТИЗОВАНЕ СКЛАДАННЯ РОЗКЛАДУ ЗАНЯТЬ".center(60))
    print("=" * 60)
    print("\n1️⃣  Генерація даних...")
    data = ScheduleData()
    print(f"   ✓ Створено {data.num_lecturers} викладачів")
    print(f"   ✓ Створено {data.num_subjects} дисциплін")
    print(f"   ✓ Створено {data.num_rooms} аудиторій")
    print(f"   ✓ Створено {data.num_groups} груп")
    print("\n2️⃣  Оптимізація розкладу...")
    optimizer     = ScheduleOptimizer(data)
    best_schedule = optimizer.optimize()
    print("\n3️⃣  Результати...")
    visualizer = ScheduleVisualizer(data, optimizer)
    visualizer.generate_report(best_schedule)
    visualizer.print_schedule_text(best_schedule)
    visualizer.plot_convergence()
    visualizer.plot_load_distribution(best_schedule)
    output_path = 'output/schedule.csv'
    df = pd.DataFrame(best_schedule)
    df.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"\n💾 Розклад збережено: {os.path.abspath(output_path)}")
    print("\n" + "=" * 60)
    print("🎉  ГОТОВО!".center(60))
    print("=" * 60)


if __name__ == "__main__":
    main()
