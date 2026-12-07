const DEMO_SLOTS = [
  ['douglas@mmu.ac.ug', 'RB4', 0, '10:00', '13:00', 'BSAF 2105/ BBA 2104/ BBMT2106/ BSE 4104'],
  ['kulzdouglas@gmail.com', 'RA3-1', 1, '8:00', '12:00', 'BSE 4101'],
  ['douglasbangirana19@gmail.com', 'RA3-1', 2, '8:00', '11:00', 'BSE 4103'],
  ['benard@mmu.ac.ug', 'RA3-1', 3, '8:00', '11:00', 'BSE 4105'],
  ['bangiranadouglas@mmu.ac.ug', 'RB7-1', 4, '10:00', '13:00', 'BSE 4102'],
];

const formatDate = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
const csvCell = (value) => {
  const text = String(value);
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};

export function createDemoTimetable(referenceDate = new Date()) {
  const monday = new Date(referenceDate);
  monday.setHours(0, 0, 0, 0);
  const daysUntilNextMonday = (8 - monday.getDay()) % 7 || 7;
  monday.setDate(monday.getDate() + daysUntilNextMonday);
  const rows = [
    ['lecturer_email', 'room_code', 'date', 'start', 'end', 'course'],
    ...DEMO_SLOTS.map(([email, room, weekday, start, end, course]) => {
      const date = new Date(monday);
      date.setDate(monday.getDate() + weekday);
      return [email, room, formatDate(date), start, end, course];
    }),
  ];
  return {
    csv: rows.map((row) => row.map(csvCell).join(',')).join('\r\n'),
    filename: `demo_timetable_${formatDate(monday)}.csv`,
  };
}
