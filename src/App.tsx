function App() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-16">
      <section className="w-full max-w-2xl rounded-3xl border border-slate-200 bg-white p-10 shadow-sm sm:p-14">
        <p className="text-sm font-semibold tracking-[0.18em] text-indigo-600 uppercase">
          SocietyOS
        </p>
        <h1 className="mt-4 text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">
          Your community, better connected.
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-8 text-slate-600">
          The application foundation is ready. Start building your society
          management experience here.
        </p>
        <div className="mt-10 flex items-center gap-3 text-sm text-slate-500">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
          Frontend initialized
        </div>
      </section>
    </main>
  );
}

export default App;
