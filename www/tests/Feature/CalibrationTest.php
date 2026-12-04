<?php

namespace Tests\Feature;

use App\Models\Account;
use App\Models\Setting;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class CalibrationTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();

        // Toujours une base en mémoire : jamais celle d'une station.
        config(['database.default' => 'sqlite', 'database.connections.sqlite.database' => ':memory:']);
        DB::purge('sqlite');
        Artisan::call('migrate', ['--force' => true]);

        DB::table('settings')->delete();
        Account::forceCreate(['id' => 1, 'name' => 'Compte', 'bath_duration' => 45, 'bath_temperature' => 50, 'bath_number_prefix' => 'T']);
        Setting::forceCreate(['id' => 1, 'account_id' => 1]);
    }

    public function test_the_station_saves_a_calibration(): void
    {
        $this->putJson('/api/calibration', ['T1offset' => -0.4, 'T2offset' => 0.3, 'Tboiler' => 50.5])->assertNoContent();

        $this->assertEquals(-0.4, Setting::find(1)->offset_t1);
        $this->assertEquals(0.3, Setting::find(1)->offset_t2);
        $this->assertEquals(50.5, Account::find(1)->bath_temperature);
    }

    public function test_the_network_cannot_use_it(): void
    {
        $this->withServerVariables(['REMOTE_ADDR' => '192.168.1.20'])
            ->withHeaders(['X-Forwarded-For' => '127.0.0.1'])
            ->putJson('/api/calibration', ['T1offset' => 0, 'T2offset' => 0, 'Tboiler' => 60])
            ->assertForbidden();

        $this->assertEquals(50, Account::find(1)->bath_temperature);
    }

    public function test_values_out_of_range_are_refused(): void
    {
        $this->putJson('/api/calibration', ['T1offset' => 30, 'T2offset' => 0, 'Tboiler' => 95])
            ->assertStatus(422);
    }
}
