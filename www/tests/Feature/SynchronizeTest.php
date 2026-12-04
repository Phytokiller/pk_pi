<?php

namespace Tests\Feature;

use App\Models\Bath;
use App\Models\Setting;
use App\Models\User;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use Tests\TestCase;

class SynchronizeTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();

        // Toujours une base en mémoire : ces tests ne doivent jamais toucher
        // à la base d'une station.
        config(['database.default' => 'sqlite', 'database.connections.sqlite.database' => ':memory:']);
        DB::purge('sqlite');
        Artisan::call('migrate', ['--force' => true]);

        DB::table('settings')->delete();
        Setting::forceCreate(['id' => 1]);
    }

    private function payload(array $users, array $baths = []): array
    {
        return [
            'account' => [
                'id' => 1, 'name' => 'Compte', 'bath_duration' => 45, 'bath_temperature' => 50,
                'bath_number_prefix' => 'T', 'default_palettes_selected' => 1, 'bath_counter' => 3,
                'users' => $users,
            ],
            'palettes' => [],
            'baths' => $baths,
        ];
    }

    private function bath(string $id, string $user, ?string $deletedAt): array
    {
        return [
            'id' => $id, 'account_id' => 1, 'counter' => 1, 'number' => 'T-1', 'user_id' => $user,
            'finished_at' => null, 'created_at' => '2026-11-01T10:00', 'updated_at' => '2026-11-01T10:00',
            'deleted_at' => $deletedAt,
        ];
    }

    public function test_a_bath_already_deleted_does_not_break_the_synchronization(): void
    {
        $user = (string) Str::uuid();
        $id = (string) Str::uuid();
        $users = [['id' => $user, 'first_name' => 'A', 'last_name' => 'B']];
        $payload = $this->payload($users, [$this->bath($id, $user, '2026-11-02 10:00:00')]);

        $this->putJson('/api/synchronize', $payload)->assertOk();
        $this->putJson('/api/synchronize', $payload)->assertOk();

        $this->assertSame(1, Bath::withTrashed()->count());
        $this->assertSame(0, Bath::count());
    }

    public function test_a_bath_from_the_manager_keeps_its_id_and_is_never_duplicated(): void
    {
        $user = (string) Str::uuid();
        $id = (string) Str::uuid();
        $users = [['id' => $user, 'first_name' => 'A', 'last_name' => 'B']];
        $payload = $this->payload($users, [$this->bath($id, $user, null)]);

        $this->putJson('/api/synchronize', $payload)->assertOk();
        $this->putJson('/api/synchronize', $payload)->assertOk();

        $this->assertSame([$id], Bath::withTrashed()->pluck('id')->all());
    }

    public function test_a_deleted_user_does_not_break_the_synchronization(): void
    {
        $user = (string) Str::uuid();
        $users = [['id' => $user, 'first_name' => 'A', 'last_name' => 'B']];

        $this->putJson('/api/synchronize', $this->payload($users))->assertOk();
        User::find($user)->delete();
        $this->putJson('/api/synchronize', $this->payload($users))->assertOk();

        $this->assertSame(1, User::withTrashed()->count());
    }

    public function test_an_account_without_users_keeps_the_current_selection(): void
    {
        $this->putJson('/api/synchronize', $this->payload([]))->assertOk();

        $this->assertNull(Setting::find(1)->user_id);
    }

    public function test_the_synchronized_account_is_returned_even_when_another_one_was_selected(): void
    {
        $user = (string) Str::uuid();
        $users = [['id' => $user, 'first_name' => 'A', 'last_name' => 'B']];

        $this->putJson('/api/synchronize', $this->payload($users))->assertOk();

        $other = $this->payload($users);
        $other['account']['id'] = 2;
        $other['account']['bath_counter'] = 42;

        $this->putJson('/api/synchronize', $other)->assertOk()->assertJsonPath('counter', 42);
        $this->assertSame(2, (int) Setting::find(1)->account_id);
    }
}
